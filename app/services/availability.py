from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.models import Appointment, TimeOff, WorkingHours, utc_now
from app.schemas import AppointmentStatus

Interval = tuple[datetime, datetime]

SLOT_STEP = timedelta(minutes=15)


def subtract_interval(free: Interval, busy: Interval) -> list[Interval]:
    free_start, free_end = free
    busy_start, busy_end = busy

    if busy_end <= free_start or busy_start >= free_end:
        return [free]

    result = []
    if busy_start > free_start:
        result.append((free_start, busy_start))
    if busy_end < free_end:
        result.append((busy_end, free_end))
    return result


def subtract_all(
    free_intervals: list[Interval], busy_intervals: list[Interval]
) -> list[Interval]:
    result = free_intervals
    for busy in busy_intervals:
        new_result = []
        for free in result:
            new_result.extend(subtract_interval(free, busy))
        result = new_result
    return result


def build_working_intervals(
    day: date, working_hours: list[tuple[time, time]], timezone: str
) -> list[Interval]:
    tz = ZoneInfo(timezone)

    result = []
    for start, end in working_hours:
        start_with_date = datetime.combine(day, start, tzinfo=tz)
        end_with_date = datetime.combine(day, end, tzinfo=tz)
        result.append((start_with_date, end_with_date))
    return result


def generate_slots(
    free_intervals: list[Interval], duration: timedelta
) -> list[datetime]:
    slots = []
    for start, end in free_intervals:
        current = start
        while current + duration <= end:
            slots.append(current)
            current += SLOT_STEP
    return slots


def available_slots(
    day: date,
    working_hours: list[tuple[time, time]],
    busy: list[Interval],
    duration_minutes: int,
    timezone: str,
    now: datetime,
) -> list[datetime]:
    free = build_working_intervals(day, working_hours, timezone)
    free = subtract_all(free, busy)
    slots = generate_slots(free, timedelta(minutes=duration_minutes))
    return [slot for slot in slots if slot > now]


async def get_professional_slots(
    db, business, professional, service, day: date
) -> list[datetime]:
    day_start = datetime.combine(day, time(0, 0), tzinfo=ZoneInfo(business.timezone))
    day_end = day_start + timedelta(days=1)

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
            Appointment.status != AppointmentStatus.CANCELLED,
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

    return available_slots(
        day=day,
        working_hours=shifts,
        busy=busy,
        duration_minutes=service.duration_minutes,
        timezone=business.timezone,
        now=utc_now(),
    )
