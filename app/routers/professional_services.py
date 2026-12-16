from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import OwnedProfessional, SessionDep
from app.models import Professional, ProfessionalService, Service
from app.schemas import (
    ProfessionalServiceCreate,
    ProfessionalServiceResponse,
    ServiceResponse,
)

router = APIRouter(
    prefix="/businesses/{business_id}/professionals/{professional_id}/services",
    tags=["professional services"],
)


@router.post(
    "", response_model=ProfessionalServiceResponse, status_code=status.HTTP_201_CREATED
)
async def create_professional_service(
    professional: OwnedProfessional,
    professional_service: ProfessionalServiceCreate,
    db: SessionDep,
):
    service = await db.get(Service, professional_service.service_id)
    if service is None or service.business_id != professional.business_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Service not found"
        )

    existing_service = await db.scalar(
        select(ProfessionalService)
        .where(ProfessionalService.professional_id == professional.id)
        .where(ProfessionalService.service_id == service.id)
    )
    if existing_service:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This professional already has this service",
        )

    new_service = ProfessionalService(
        professional_id=professional.id,
        service_id=service.id,
    )

    db.add(new_service)
    await db.commit()
    await db.refresh(new_service)

    return new_service


@router.get("", response_model=list[ServiceResponse])
async def list_professional_services(
    business_id: int,
    professional_id: int,
    db: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    professional = await db.get(Professional, professional_id)
    if professional is None or professional.business_id != business_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Professional not found"
        )

    services = await db.scalars(
        select(Service)
        .join(ProfessionalService, ProfessionalService.service_id == Service.id)
        .where(ProfessionalService.professional_id == professional.id)
        .order_by(Service.name)
        .offset(offset)
        .limit(limit)
    )

    return services.all()


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_professional_service(
    service_id: int, professional: OwnedProfessional, db: SessionDep
):
    professional_service = await db.scalar(
        select(ProfessionalService)
        .where(ProfessionalService.professional_id == professional.id)
        .where(ProfessionalService.service_id == service_id)
    )
    if professional_service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Professional service not found",
        )

    await db.delete(professional_service)
    await db.commit()
