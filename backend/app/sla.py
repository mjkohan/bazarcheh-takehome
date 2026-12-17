"""Business-hours arithmetic for the support SLA.

Support works Saturday to Wednesday, 09:00-17:00 Tehran time, and is closed
on Thursdays, Fridays and official holidays. All arithmetic happens on Tehran
wall-clock time; callers pass and receive tz-aware datetimes.
"""
from __future__ import annotations

import math
from datetime import date, datetime, time, timedelta

import jdatetime

from .config import TEHRAN_TZ

BUSINESS_START = time(9, 0)
BUSINESS_END = time(17, 0)
# Python weekday(): Monday=0 ... Sunday=6. Saturday, Sunday, Monday, Tuesday, Wednesday.
BUSINESS_WEEKDAYS = frozenset({5, 6, 0, 1, 2})

# Official holidays for 1405 (2026-03-21 .. 2027-03-20), as listed by support.
HOLIDAYS_JALALI: tuple[str, ...] = (
    "1405/01/01", "1405/01/02", "1405/01/03", "1405/01/04", "1405/01/12", "1405/01/13",
    "1405/01/25", "1405/03/07", "1405/03/14", "1405/03/15", "1405/04/05", "1405/04/06",
    "1405/05/15", "1405/05/23", "1405/05/25", "1405/06/01", "1405/06/10", "1405/08/24",
    "1405/10/03", "1405/10/17", "1405/11/05", "1405/11/22", "1405/12/10", "1405/12/20",
    "1405/12/21", "1405/12/29",
)


def _jalali_to_gregorian(value: str) -> date:
    year, month, day = (int(part) for part in value.split("/"))
    return jdatetime.date(year, month, day).togregorian()


HOLIDAYS: frozenset[date] = frozenset(_jalali_to_gregorian(d) for d in HOLIDAYS_JALALI)


def is_business_day(day: date) -> bool:
    """True when support is open on this Tehran calendar day."""
    return day.weekday() in BUSINESS_WEEKDAYS and day not in HOLIDAYS


def business_minutes_between(start: datetime, end: datetime) -> float:
    """Business minutes in the half-open interval ``[start, end)``; 0 if ``end <= start``."""
    if end <= start:
        return 0.0
    start = start.astimezone(TEHRAN_TZ)
    end = end.astimezone(TEHRAN_TZ)

    total = timedelta(0)
    day = start.date()
    while day <= end.date():
        if is_business_day(day):
            opens = datetime.combine(day, BUSINESS_START, tzinfo=TEHRAN_TZ)
            closes = datetime.combine(day, BUSINESS_END, tzinfo=TEHRAN_TZ)
            lo, hi = max(opens, start), min(closes, end)
            if hi > lo:
                total += hi - lo
        day += timedelta(days=1)
    return total.total_seconds() / 60.0


def business_hours_between(start: datetime, end: datetime) -> float:
    """Business hours in ``[start, end)``."""
    return business_minutes_between(start, end) / 60.0


def business_minutes_left(received_at: datetime, now: datetime, sla_hours: float) -> int:
    """Whole business minutes until the SLA breaks; ``<= 0`` means breached.

    Rounded up, so the value reaches 0 exactly when the elapsed business time
    reaches the SLA ("exactly 2 hours already counts as urgent").
    """
    left = sla_hours * 60.0 - business_minutes_between(received_at, now)
    return math.ceil(left - 1e-9) or 0  # tolerance for float noise; `or 0` turns -0 into 0


def calendar_payload() -> dict[str, object]:
    """The calendar in a form the dashboard can use to keep its countdown live."""
    offset = TEHRAN_TZ.utcoffset(None)
    return {
        "timezone": "Asia/Tehran",
        "utc_offset_minutes": int(offset.total_seconds() // 60) if offset else 0,
        "open": BUSINESS_START.strftime("%H:%M"),
        "close": BUSINESS_END.strftime("%H:%M"),
        # JavaScript Date.getDay() numbering: Sunday=0 ... Saturday=6
        "workdays": sorted((wd + 1) % 7 for wd in BUSINESS_WEEKDAYS),
        "holidays": sorted(d.isoformat() for d in HOLIDAYS),
    }
