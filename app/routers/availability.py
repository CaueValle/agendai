from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import SessionDep
from app.models import (
    Appointment,
    Business,
    Professional,
    ProfessionalService,
    Service,
    TimeOff,
    WorkingHours,
    utc_now,
)
from app.schemas import ProfessionalAvailabilityResponse
from app.services.availability import available_slots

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
    day_start = datetime.combine(day, time(0, 0), tzinfo=ZoneInfo(business.timezone))
    day_end = day_start + timedelta(days=1)

    for professional in professionals:
        working_hours = await db.scalars(
            select(WorkingHours)
            .where(
                WorkingHours.professional_id == professional.id,
                WorkingHours.weekday == day.weekday(),
            )
            .order_by(WorkingHours.start_time)
        )

        shifts = [(wh.start_time, wh.end_time) for wh in working_hours]

        appointments = await db.scalars(
            select(Appointment).where(
                Appointment.professional_id == professional.id,
                Appointment.start_time < day_end,
                Appointment.end_time > day_start,
                Appointment.status != "cancelled",
            )
        )

        time_offs = await db.scalars(
            select(TimeOff).where(
                TimeOff.professional_id == professional.id,
                TimeOff.start_time < day_end,
                TimeOff.end_time > day_start,
            )
        )

        busy = [(a.start_time, a.end_time) for a in appointments]
        busy += [(t.start_time, t.end_time) for t in time_offs]

        slots = available_slots(
            day=day,
            working_hours=shifts,
            busy=busy,
            duration_minutes=service.duration_minutes,
            timezone=business.timezone,
            now=utc_now(),
        )

        results.append(
            ProfessionalAvailabilityResponse(
                professional_id=professional.id,
                professional_name=professional.name,
                slots=slots,
            )
        )

    return results
