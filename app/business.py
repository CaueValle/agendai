from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.core.deps import CurrentUser, SessionDep
from app.core.utilits import generate_unique_slug
from app.models import Business, Membership
from app.schemas import BusinessCreate, BusinessResponse, BusinessUpdate, Role

router = APIRouter(prefix="/business", tags=["business"])


@router.post("", response_model=BusinessResponse, status_code=status.HTTP_201_CREATED)
async def create_business(
    new_business: BusinessCreate, current_user: CurrentUser, db: SessionDep
):
    if new_business.slug:
        exists = await db.scalar(
            select(Business).where(Business.slug == new_business.slug)
        )
        if exists:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="Slug already in use")
        new_slug = new_business.slug
    else:
        new_slug = await generate_unique_slug(db, new_business.name)

    business = Business(
        name=new_business.name,
        slug=new_slug,
        timezone=new_business.timezone.value,
        owner_id=current_user.id,
    )

    db.add(business)
    await db.flush()

    db.add(
        Membership(user_id=current_user.id, business_id=business.id, role=Role.OWNER)
    )
    await db.commit()
    await db.refresh(business)

    return business


@router.get("/{business_id}", response_model=BusinessResponse)
async def get_business(business_id: int, db: SessionDep):
    business = await db.get(Business, business_id)
    if not business:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Business not found")

    return business


@router.get("", response_model=list[BusinessResponse])
async def list_businesses(
    db: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    stmt = select(Business).order_by(Business.id).offset(offset).limit(limit)

    businesses = (await db.scalars(stmt)).all()

    return businesses


@router.patch("/{business_id}", response_model=BusinessResponse)
async def update_business(
    business_id: int,
    current_user: CurrentUser,
    business_update: BusinessUpdate,
    db: SessionDep,
):
    business = await db.get(Business, business_id)
    if not business:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Business not found")

    if business.owner_id != current_user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this business",
        )

    business_data = business_update.model_dump(exclude_unset=True, exclude_none=True)

    new_slug = business_data.get("slug")
    if new_slug and new_slug != business.slug:
        exists = await db.scalar(select(Business.id).where(Business.slug == new_slug))
        if exists:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="Slug already in use")

    for field, value in business_data.items():
        setattr(business, field, value)

    await db.commit()
    await db.refresh(business)

    return business


@router.delete("/{business_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_business(business_id: int, current_user: CurrentUser, db: SessionDep):
    business = await db.get(Business, business_id)
    if not business:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Business not found")

    if business.owner_id != current_user.id:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this business",
        )

    await db.delete(business)
    await db.commit()
