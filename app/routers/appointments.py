from datetime import timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import CurrentUser, OwnedBusiness, SessionDep
from app.models import (
    Appointment,
    Business,
    Membership,
    Professional,
    ProfessionalService,
    Service,
)
from app.schemas import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentStatus,
)
from app.services.availability import get_professional_slots

router = APIRouter(
    prefix="/businesses/{business_id}/appointments", tags=["appointments"]
)
me_router = APIRouter(prefix="/me", tags=["me"])


@router.post(
    "", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED
)
async def create_appointment(
    appointment: AppointmentCreate,
    business_id: int,
    current_user: CurrentUser,
    db: SessionDep,
):
    business = await db.get(Business, business_id)

    if business is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Business not found"
        )

    professional = await db.get(Professional, appointment.professional_id)

    if (
        professional is None
        or professional.business_id != business_id
        or not professional.is_active
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Professional not found"
        )

    service = await db.get(Service, appointment.service_id)

    if service is None or service.business_id != business_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Service not found"
        )

    professional_service = await db.scalar(
        select(ProfessionalService).where(
            ProfessionalService.professional_id == professional.id,
            ProfessionalService.service_id == service.id,
        )
    )

    if professional_service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This professional doesn't offer this service",
        )

    local_start_time = appointment.start_time.astimezone(ZoneInfo(business.timezone))
    slots = await get_professional_slots(
        db, business, professional, service, local_start_time.date()
    )

    if appointment.start_time not in slots:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Professional doesn't have this time available",
        )

    new_appointment = Appointment(
        business_id=business.id,
        professional_id=professional.id,
        service_id=service.id,
        user_id=current_user.id,
        start_time=appointment.start_time,
        end_time=appointment.start_time + timedelta(minutes=service.duration_minutes),
        price_amount=service.price_amount,
        status=AppointmentStatus.SCHEDULED,
    )

    db.add(new_appointment)
    await db.commit()
    await db.refresh(new_appointment)

    return new_appointment


@router.get("", response_model=list[AppointmentResponse])
async def list_appointments(
    business: OwnedBusiness,
    db: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    appointments = await db.scalars(
        select(Appointment)
        .where(Appointment.business_id == business.id)
        .order_by(Appointment.start_time)
        .offset(offset)
        .limit(limit)
    )

    return appointments.all()


@me_router.get("/appointments", response_model=list[AppointmentResponse])
async def list_my_appointments(
    current_user: CurrentUser,
    db: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    appointments = await db.scalars(
        select(Appointment)
        .where(Appointment.user_id == current_user.id)
        .order_by(Appointment.start_time)
        .offset(offset)
        .limit(limit)
    )

    return appointments.all()


@router.post("/{appointment_id}/cancel", response_model=AppointmentResponse)
async def cancel_appointment(
    business_id: int, appointment_id: int, current_user: CurrentUser, db: SessionDep
):
    appointment = await db.get(Appointment, appointment_id)

    if appointment is None or appointment.business_id != business_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found"
        )

    if appointment.user_id != current_user.id:
        membership = await db.scalar(
            select(Membership).where(
                Membership.user_id == current_user.id,
                Membership.business_id == business_id,
            )
        )
        if membership is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to do this",
            )

    if appointment.status == AppointmentStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Appointment already cancelled"
        )

    appointment.status = AppointmentStatus.CANCELLED

    await db.commit()
    await db.refresh(appointment)

    return appointment
