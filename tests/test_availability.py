from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from app.services.availability import available_slots

SP = ZoneInfo("America/Sao_Paulo")
TZ = "America/Sao_Paulo"
DAY = date(2026, 12, 22)
BEFORE = datetime(2026, 12, 20, 12, 0, tzinfo=SP)


def hours(slots):
    return [slot.strftime("%H:%M") for slot in slots]


def test_availability_no_appointments():
    slots = available_slots(
        day=DAY,
        working_hours=[(time(9, 0), time(10, 0))],
        busy=[],
        duration_minutes=30,
        timezone=TZ,
        now=datetime(2026, 12, 20, tzinfo=ZoneInfo("America/Sao_Paulo")),
    )

    assert hours(slots) == ["09:00", "09:15", "09:30"]


def test_availability_lunch_dont_show():
    slots = available_slots(
        day=DAY,
        working_hours=[(time(9, 0), time(12, 0)), (time(13, 0), time(18, 0))],
        busy=[],
        duration_minutes=60,
        timezone=TZ,
        now=BEFORE,
    )

    result = hours(slots)

    for hour in ["11:15", "11:30", "11:45", "12:00", "12:15", "12:30", "12:45"]:
        assert hour not in result
    assert "11:00" in result
    assert "13:00" in result


def test_availability_dont_fit_in_the_end_of_shift():
    slots = available_slots(
        day=DAY,
        working_hours=[(time(9, 0), time(10, 0))],
        busy=[],
        duration_minutes=45,
        timezone=TZ,
        now=BEFORE,
    )

    assert hours(slots) == ["09:00", "09:15"]


def test_availability_appointment_in_the_middle():
    slots = available_slots(
        day=DAY,
        working_hours=[(time(9, 0), time(12, 0))],
        busy=[
            (
                datetime(2026, 12, 22, 10, 0, tzinfo=SP),
                datetime(2026, 12, 22, 10, 45, tzinfo=SP),
            )
        ],
        duration_minutes=30,
        timezone=TZ,
        now=BEFORE,
    )

    result = hours(slots)

    for hour in ["09:45", "10:00", "10:15", "10:30"]:
        assert hour not in result
    assert "09:30" in result
    assert "10:45" in result


def test_availability_full_busy_day():
    slots = available_slots(
        day=DAY,
        working_hours=[(time(9, 0), time(12, 0)), (time(13, 0), time(18, 0))],
        busy=[
            (
                datetime(2026, 12, 22, 8, 0, tzinfo=SP),
                datetime(2026, 12, 22, 12, 0, tzinfo=SP),
            ),
            (
                datetime(2026, 12, 22, 13, 0, tzinfo=SP),
                datetime(2026, 12, 22, 19, 0, tzinfo=SP),
            ),
        ],
        duration_minutes=30,
        timezone=TZ,
        now=BEFORE,
    )

    assert slots == []


def test_availability_before_now_dont_show():
    slots = available_slots(
        day=DAY,
        working_hours=[(time(9, 0), time(12, 0))],
        busy=[],
        duration_minutes=45,
        timezone=TZ,
        now=datetime(2026, 12, 22, 10, 30, tzinfo=SP),
    )

    assert hours(slots) == ["10:45", "11:00", "11:15"]


def test_availability_not_working_hours():
    slots = available_slots(
        day=DAY, working_hours=[], busy=[], duration_minutes=45, timezone=TZ, now=BEFORE
    )

    assert slots == []


def test_availability_slots_in_business_timezone():
    slots = available_slots(
        day=DAY,
        working_hours=[(time(9, 0), time(10, 0))],
        busy=[],
        duration_minutes=45,
        timezone=TZ,
        now=BEFORE,
    )

    assert slots == [
        datetime(2026, 12, 22, 12, 0, tzinfo=ZoneInfo("UTC")),
        datetime(2026, 12, 22, 12, 15, tzinfo=ZoneInfo("UTC")),
    ]


def test_availability_busy_in_utc_local_time():
    slots = available_slots(
        day=DAY,
        working_hours=[(time(9, 0), time(10, 0))],
        busy=[
            (
                datetime(2026, 12, 22, 12, 0, tzinfo=ZoneInfo("UTC")),
                datetime(2026, 12, 22, 12, 30, tzinfo=ZoneInfo("UTC")),
            )
        ],
        duration_minutes=30,
        timezone=TZ,
        now=BEFORE,
    )

    assert "09:00" not in hours(slots)
