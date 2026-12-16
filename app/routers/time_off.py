from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import (
    OwnedProfessional,
    SessionDep,
)
from app.models import TimeOff
from app.schemas import (
    TimeOffCreate,
    TimeOffResponse,
    TimeOffUpdate,
)

router = APIRouter(
    prefix="/businesses/{business_id}/professionals/{professional_id}/time-off",
    tags=["time off"],
)


@router.post("", response_model=TimeOffResponse, status_code=status.HTTP_201_CREATED)
async def create_time_off(
    professional: OwnedProfessional, time_off: TimeOffCreate, db: SessionDep
):
    new_time_off = TimeOff(
        professional_id=professional.id,
        start_time=time_off.start_time,
        end_time=time_off.end_time,
        reason=time_off.reason,
    )

    db.add(new_time_off)
    await db.commit()
    await db.refresh(new_time_off)

    return new_time_off


@router.get("/{time_off_id}", response_model=TimeOffResponse)
async def get_time_off(
    professional: OwnedProfessional, time_off_id: int, db: SessionDep
):
    time_off = await db.get(TimeOff, time_off_id)

    if time_off is None or time_off.professional_id != professional.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Time off not found"
        )

    return time_off


@router.get("", response_model=list[TimeOffResponse])
async def list_time_off(
    professional: OwnedProfessional,
    db: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    time_off = await db.scalars(
        select(TimeOff)
        .where(TimeOff.professional_id == professional.id)
        .order_by(TimeOff.start_time)
        .offset(offset)
        .limit(limit)
    )

    return time_off.all()


@router.patch("/{time_off_id}", response_model=TimeOffResponse)
async def update_time_off(
    professional: OwnedProfessional,
    new_time_off: TimeOffUpdate,
    time_off_id: int,
    db: SessionDep,
):
    time_off_update = await db.get(TimeOff, time_off_id)

    if time_off_update is None or time_off_update.professional_id != professional.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Time off not found"
        )
    time_off_data = new_time_off.model_dump(exclude_unset=True, exclude_none=True)

    start_time = time_off_data.get("start_time", time_off_update.start_time)
    end_time = time_off_data.get("end_time", time_off_update.end_time)

    if start_time >= end_time:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Start time must be before end time",
        )

    for field, value in time_off_data.items():
        setattr(time_off_update, field, value)

    await db.commit()
    await db.refresh(time_off_update)

    return time_off_update


@router.delete("/{time_off_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_time_off(
    professional: OwnedProfessional, time_off_id: int, db: SessionDep
):
    time_off = await db.get(TimeOff, time_off_id)

    if time_off is None or time_off.professional_id != professional.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Time off not found"
        )

    await db.delete(time_off)
    await db.commit()
