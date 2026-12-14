from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import (
    OwnedProfessional,
    OwnedWorkingHours,
    SessionDep,
)
from app.models import Professional, WorkingHours
from app.schemas import (
    Weekday,
    WorkingHoursCreate,
    WorkingHoursResponse,
    WorkingHoursUpdate,
)

router = APIRouter(
    prefix="/businesses/{business_id}/professionals/{professional_id}/working-hours",
    tags=["working hours"],
)


@router.post(
    "", response_model=WorkingHoursResponse, status_code=status.HTTP_201_CREATED
)
async def create_working_hour(
    professional: OwnedProfessional,
    working_hour: WorkingHoursCreate,
    db: SessionDep,
):
    conflict = await db.scalar(
        select(WorkingHours.id).where(
            WorkingHours.professional_id == professional.id,
            WorkingHours.weekday == working_hour.weekday.value,
            WorkingHours.start_time < working_hour.end_time,
            WorkingHours.end_time > working_hour.start_time,
        )
    )
    if conflict:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Working hours overlap")

    new_working_hour = WorkingHours(
        professional_id=professional.id,
        start_time=working_hour.start_time,
        end_time=working_hour.end_time,
        weekday=working_hour.weekday.value,
    )

    db.add(new_working_hour)
    await db.commit()
    await db.refresh(new_working_hour)

    return new_working_hour


@router.get("/{working_hour_id}", response_model=WorkingHoursResponse)
async def get_working_hours(
    business_id: int, professional_id: int, working_hour_id: int, db: SessionDep
):
    professional = await db.get(Professional, professional_id)

    if professional is None or professional.business_id != business_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Professional not found")

    working_hour = await db.get(WorkingHours, working_hour_id)

    if working_hour is None or working_hour.professional_id != professional.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Working Hours not found")

    return working_hour


@router.get("", response_model=list[WorkingHoursResponse])
async def list_working_hours(
    business_id: int,
    professional_id: int,
    db: SessionDep,
    weekday: Weekday | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    professional = await db.get(Professional, professional_id)

    if professional is None or professional.business_id != business_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Professional not found")

    stmt = select(WorkingHours).where(WorkingHours.professional_id == professional_id)

    if weekday is not None:
        stmt = stmt.where(WorkingHours.weekday == weekday)

    working_hours = await db.scalars(
        stmt.order_by(WorkingHours.weekday, WorkingHours.start_time)
        .offset(offset)
        .limit(limit)
    )

    return working_hours.all()


@router.patch("/{working_hour_id}", response_model=WorkingHoursResponse)
async def update_working_hours(
    working_hour: OwnedWorkingHours,
    working_hour_update: WorkingHoursUpdate,
    db: SessionDep,
):

    working_hour_data = working_hour_update.model_dump(
        exclude_unset=True, exclude_none=True
    )

    weekday = working_hour_data.get("weekday", working_hour.weekday)
    start_time = working_hour_data.get("start_time", working_hour.start_time)
    end_time = working_hour_data.get("end_time", working_hour.end_time)

    if start_time >= end_time:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Start time must be before end time",
        )
    existing_working_hour = await db.scalar(
        select(WorkingHours)
        .where(WorkingHours.professional_id == working_hour.professional_id)
        .where(WorkingHours.weekday == weekday)
        .where(WorkingHours.start_time < end_time)
        .where(WorkingHours.end_time > start_time)
        .where(WorkingHours.id != working_hour.id)
    )

    if existing_working_hour:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Working hours overlap")

    for field, value in working_hour_data.items():
        setattr(working_hour, field, value)

    await db.commit()
    await db.refresh(working_hour)

    return working_hour


@router.delete("/{working_hour_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_working_hours(working_hour: OwnedWorkingHours, db: SessionDep):

    await db.delete(working_hour)
    await db.commit()
