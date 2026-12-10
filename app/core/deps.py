from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_async_session
from app.core.security import decode_access_token
from app.models import Business, Professional, User, WorkingHours

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

SessionDep = Annotated[AsyncSession, Depends(get_async_session)]


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep
) -> User:
    credential_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except InvalidTokenError, KeyError, ValueError:
        raise credential_exception from None

    user = await session.get(User, user_id)
    if user is None:
        raise credential_exception
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_owned_business(
    business_id: int, current_user: CurrentUser, db: SessionDep
) -> Business:
    business = await db.get(Business, business_id)
    if business is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Business not found"
        )
    if business.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not the owner of this business",
        )

    return business


OwnedBusiness = Annotated[Business, Depends(get_owned_business)]


async def get_owned_professional(
    professional_id: int, business: OwnedBusiness, db: SessionDep
) -> Professional:
    professional = await db.get(Professional, professional_id)

    if professional is None or professional.business_id != business.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Professional not found")

    return professional


OwnedProfessional = Annotated[Professional, Depends(get_owned_professional)]


async def get_owned_working_hours(
    working_hour_id: int, professional: OwnedProfessional, db: SessionDep
):
    working_hour = await db.get(WorkingHours, working_hour_id)

    if working_hour is None or working_hour.professional_id != professional.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Working Hours not found")

    return working_hour


OwnedWorkingHours = Annotated[WorkingHours, Depends(get_owned_working_hours)]
