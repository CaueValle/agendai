from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.core.deps import OwnedBusiness, SessionDep
from app.models import Business, Service
from app.schemas import ServiceCreate, ServiceResponse, ServiceUpdate

router = APIRouter(prefix="/businesses/{business_id}/services", tags=["services"])


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
async def create_service(
    business: OwnedBusiness, new_service: ServiceCreate, db: SessionDep
):
    existing_service = await db.scalar(
        select(Service).where(
            func.lower(Service.name) == new_service.name.lower(),
            Service.business_id == business.id,
        )
    )
    if existing_service:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail="A service with this name already exists for this business.",
        )

    service = Service(
        name=new_service.name,
        duration_minutes=new_service.duration_minutes,
        price_amount=new_service.price_amount,
        is_active=new_service.is_active,
        business_id=business.id,
    )

    db.add(service)
    await db.commit()
    await db.refresh(service)

    return service


@router.get("/{service_id}", response_model=ServiceResponse)
async def get_service(business_id: int, service_id: int, db: SessionDep):
    service = await db.get(Service, service_id)
    if service is None or service.business_id != business_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Service not found")
    return service


@router.get("", response_model=list[ServiceResponse])
async def list_services(
    business_id: int,
    db: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    if await db.get(Business, business_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Business not found")

    services = await db.scalars(
        select(Service)
        .where(Service.business_id == business_id)
        .order_by(Service.id)
        .offset(offset)
        .limit(limit)
    )

    return services.all()


@router.patch("/{service_id}", response_model=ServiceResponse)
async def update_service(
    business: OwnedBusiness,
    service_id: int,
    service_update: ServiceUpdate,
    db: SessionDep,
):
    service = await db.get(Service, service_id)
    if service is None or service.business_id != business.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Service not found")

    service_data = service_update.model_dump(exclude_unset=True, exclude_none=True)

    new_name = service_data.get("name")
    if new_name and new_name != service.name:
        existing_service = await db.scalar(
            select(Service).where(
                func.lower(Service.name) == new_name.lower(),
                Service.business_id == business.id,
                Service.id != service.id,
            )
        )
        if existing_service:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                detail="A service with this name already exists for this business.",
            )

    for field, value in service_data.items():
        setattr(service, field, value)

    await db.commit()
    await db.refresh(service)

    return service


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_service(business: OwnedBusiness, service_id: int, db: SessionDep):
    service = await db.get(Service, service_id)
    if service is None or service.business_id != business.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Service not found")

    await db.delete(service)
    await db.commit()
