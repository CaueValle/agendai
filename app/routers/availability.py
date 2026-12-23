from datetime import date

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import SessionDep
from app.models import (
    Business,
    Professional,
    ProfessionalService,
    Service,
)
from app.schemas import ProfessionalAvailabilityResponse
from app.services.availability import get_professional_slots

router = APIRouter(
    prefix="/businesses/{business_id}/availability", tags=["availability"]
)


@router.get("", response_model=list[ProfessionalAvailabilityResponse])
async def get_availability(
    business_id: int,
    service_id: int,
    day: date,
    db: SessionDep,
    professional_id: int | None = None,
):
    business = await db.get(Business, business_id)

    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Business not found"
        )

    service = await db.get(Service, service_id)

    if service is None or service.business_id != business.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Service not found"
        )

    stmt = (
        select(Professional)
        .join(
            ProfessionalService, ProfessionalService.professional_id == Professional.id
        )
        .where(
            Professional.business_id == business.id,
            ProfessionalService.service_id == service_id,
            Professional.is_active,
        )
    )

    if professional_id is not None:
        stmt = stmt.where(Professional.id == professional_id)

    professionals = (await db.scalars(stmt)).all()

    if professional_id is not None and not professionals:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Professional not found"
        )

    results = []
    for professional in professionals:
        slots = await get_professional_slots(db, business, professional, service, day)
        results.append(
            ProfessionalAvailabilityResponse(
                professional_id=professional.id,
                professional_name=professional.name,
                slots=slots,
            )
        )
    return results
