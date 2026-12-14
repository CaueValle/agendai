from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import OwnedBusiness, SessionDep
from app.models import Business, Professional
from app.schemas import ProfessionalCreate, ProfessionalResponse, ProfessionalUpdate

router = APIRouter(
    prefix="/businesses/{business_id}/professionals", tags=["professionals"]
)


@router.post(
    "", response_model=ProfessionalResponse, status_code=status.HTTP_201_CREATED
)
async def create_professional(
    business: OwnedBusiness, professional: ProfessionalCreate, db: SessionDep
):
    new_professional = Professional(
        name=professional.name, bio=professional.bio, business_id=business.id
    )

    db.add(new_professional)
    await db.commit()
    await db.refresh(new_professional)

    return new_professional


@router.get("/{professional_id}", response_model=ProfessionalResponse)
async def get_professional(business_id: int, professional_id: int, db: SessionDep):
    professional = await db.get(Professional, professional_id)
    if professional is None or business_id != professional.business_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Professional not found"
        )

    return professional


@router.get("", response_model=list[ProfessionalResponse])
async def list_professional(
    business_id: int,
    db: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    if await db.get(Business, business_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Business not found")

    services = await db.scalars(
        select(Professional)
        .where(Professional.business_id == business_id)
        .order_by(Professional.id)
        .offset(offset)
        .limit(limit)
    )

    return services.all()


@router.patch("/{professional_id}", response_model=ProfessionalResponse)
async def update_professional(
    business: OwnedBusiness,
    professional_id: int,
    professional_update: ProfessionalUpdate,
    db: SessionDep,
):
    professional = await db.get(Professional, professional_id)
    if professional is None or professional.business_id != business.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Professional not found")

    professional_data = professional_update.model_dump(exclude_unset=True)

    for field, value in professional_data.items():
        setattr(professional, field, value)

    await db.commit()
    await db.refresh(professional)

    return professional


@router.delete("/{professional_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_professional(
    business: OwnedBusiness, professional_id: int, db: SessionDep
):
    professional = await db.get(Professional, professional_id)
    if professional is None or professional.business_id != business.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Professional not found"
        )

    await db.delete(professional)
    await db.commit()
