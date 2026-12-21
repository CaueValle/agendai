from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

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
