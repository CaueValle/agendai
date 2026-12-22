import enum
from datetime import datetime, time
from decimal import Decimal
from typing import Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


class ResponseBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class BaseCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class Timezone(enum.StrEnum):
    AMERICA_SAO_PAULO = "America/Sao_Paulo"
    AMERICA_NEW_YORK = "America/New_York"
    EUROPE_LONDON = "Europe/London"
    ASIA_TOKYO = "Asia/Tokyo"


class Role(enum.StrEnum):
    OWNER = "owner"
    STAFF = "staff"


class AppointmentStatus(enum.StrEnum):
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    NO_SHOW = "no_show"


class Weekday(enum.IntEnum):
    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4
    SATURDAY = 5
    SUNDAY = 6


class UserBase(BaseCreate):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=72)


class UserResponse(UserBase, ResponseBase):
    id: int
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BusinessCreate(BaseCreate):
    name: str = Field(min_length=1, max_length=100)
    slug: str | None = Field(
        default=None, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=100
    )
    timezone: Timezone


class BusinessUpdate(BaseCreate):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    slug: str | None = Field(
        default=None, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$", max_length=100
    )
    timezone: Timezone | None = None


class BusinessResponse(BusinessCreate, ResponseBase):
    id: int
    owner_id: int
    created_at: datetime


class MembershipCreate(BaseCreate):
    role: Role


class MembershipResponse(MembershipCreate, ResponseBase):
    id: int
    user_id: int
    business_id: int
    created_at: datetime


class ServiceCreate(BaseCreate):
    name: str = Field(min_length=1, max_length=100)
    duration_minutes: int = Field(gt=0, le=480)
    price_amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    is_active: bool = True


class ServiceResponse(ServiceCreate, ResponseBase):
    id: int
    business_id: int
    created_at: datetime


class ServiceUpdate(BaseCreate):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    duration_minutes: int | None = Field(default=None, gt=0, le=480)
    price_amount: Decimal | None = Field(
        default=None, gt=0, max_digits=10, decimal_places=2
    )
    is_active: bool | None = None


class ProfessionalCreate(BaseCreate):
    name: str = Field(min_length=1, max_length=100)
    bio: str | None = Field(default=None, max_length=500)
    is_active: bool = True


class ProfessionalResponse(ProfessionalCreate, ResponseBase):
    id: int
    business_id: int
    created_at: datetime


class ProfessionalUpdate(BaseCreate):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    bio: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None

    @field_validator("name", "is_active")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("this field cannot be null")
        return value


class ProfessionalServiceCreate(BaseCreate):
    service_id: int


class ProfessionalServiceResponse(ProfessionalServiceCreate, ResponseBase):
    id: int
    created_at: datetime


class WorkingHoursCreate(BaseCreate):
    start_time: time
    end_time: time
    weekday: Weekday

    @model_validator(mode="after")
    def check_times(self) -> Self:
        if self.end_time <= self.start_time:
            raise ValueError("start_time must be before end_time")
        return self


class WorkingHoursResponse(WorkingHoursCreate, ResponseBase):
    id: int
    created_at: datetime


class WorkingHoursUpdate(BaseCreate):
    start_time: time | None = None
    end_time: time | None = None
    weekday: Weekday | None = None

    @model_validator(mode="after")
    def check_times(self) -> Self:
        if self.start_time is not None and self.end_time is not None:
            if self.end_time <= self.start_time:
                raise ValueError("start_time must be before end_time")
        return self


class TimeOffCreate(BaseCreate):
    start_time: AwareDatetime
    end_time: AwareDatetime
    reason: str = Field(min_length=1, max_length=255)

    @model_validator(mode="after")
    def check_times(self) -> Self:
        if self.end_time <= self.start_time:
            raise ValueError("start_time must be before end_time")
        return self


class TimeOffResponse(TimeOffCreate, ResponseBase):
    id: int
    created_at: datetime


class TimeOffUpdate(BaseCreate):
    start_time: AwareDatetime | None = None
    end_time: AwareDatetime | None = None
    reason: str | None = Field(default=None, min_length=1, max_length=255)

    @model_validator(mode="after")
    def check_times(self) -> Self:
        if self.start_time is not None and self.end_time is not None:
            if self.end_time <= self.start_time:
                raise ValueError("start_time must be before end_time")
        return self


class AppointmentCreate(BaseCreate):
    professional_id: int
    service_id: int
    start_time: AwareDatetime


class AppointmentResponse(AppointmentCreate, ResponseBase):
    id: int
    business_id: int
    user_id: int
    created_at: datetime
    end_time: datetime
    price_amount: Decimal
    status: AppointmentStatus


class AppointmentUpdate(BaseCreate):
    start_time: AwareDatetime | None = None
    status: AppointmentStatus | None = None


class ProfessionalAvailabilityResponse(ResponseBase):
    professional_id: int
    professional_name: str
    slots: list[datetime]
