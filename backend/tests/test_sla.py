from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from app.config import TEHRAN_TZ
from app.sla import (
    HOLIDAYS,
    business_hours_between,
    business_minutes_between,
    business_minutes_left,
    calendar_payload,
    is_business_day,
)


def _teh(*args: int) -> datetime:
    """Tehran wall-clock time."""
    return datetime(*args, tzinfo=TEHRAN_TZ)


def test_week_is_saturday_to_wednesday() -> None:
    # 2026-10-24 is a Saturday
    days = [date(2026, 10, 24) + timedelta(days=i) for i in range(7)]
    assert [is_business_day(d) for d in days] == [True, True, True, True, True, False, False]


def test_holidays_are_converted_from_jalali() -> None:
    assert len(HOLIDAYS) == 26
    assert date(2026, 3, 21) in HOLIDAYS  # 1405/01/01 Nowruz
    assert date(2026, 4, 14) in HOLIDAYS  # 1405/01/25
    assert date(2027, 3, 20) in HOLIDAYS  # 1405/12/29
    assert not is_business_day(date(2026, 4, 14))  # a Tuesday, but a holiday


def test_hours_count_in_tehran_time_not_utc() -> None:
    # 05:00-06:30 UTC on a Monday = 08:30-10:00 Tehran -> only 09:00-10:00 counts
    start = datetime(2026, 10, 26, 5, 0, tzinfo=UTC)
    end = datetime(2026, 10, 26, 6, 30, tzinfo=UTC)
    assert business_minutes_between(start, end) == 60


def test_within_one_day() -> None:
    assert business_hours_between(_teh(2026, 10, 26, 10, 0), _teh(2026, 10, 26, 13, 30)) == 3.5


def test_skips_nights() -> None:
    # Monday 16:30 -> Tuesday 09:30: 30 min + 30 min
    assert business_minutes_between(_teh(2026, 10, 26, 16, 30), _teh(2026, 10, 27, 9, 30)) == 60


def test_skips_thursday_and_friday() -> None:
    # Wednesday 16:00 -> Saturday 10:00: one hour each side of the weekend
    assert business_minutes_between(_teh(2026, 10, 28, 16, 0), _teh(2026, 10, 31, 10, 0)) == 120


def test_skips_holidays() -> None:
    # Monday 2026-04-13 16:30 -> Wednesday 04-15 09:30, Tuesday 1405/01/25 is a holiday
    assert business_minutes_between(_teh(2026, 4, 13, 16, 30), _teh(2026, 4, 15, 9, 30)) == 60


def test_message_received_out_of_hours_starts_at_next_opening() -> None:
    # Thursday evening message, now is Saturday 10:00: only Saturday 09:00-10:00 counts
    assert business_minutes_between(_teh(2026, 10, 29, 20, 0), _teh(2026, 10, 31, 10, 0)) == 60


def test_empty_or_reversed_interval() -> None:
    t = _teh(2026, 10, 26, 10, 0)
    assert business_minutes_between(t, t) == 0.0
    assert business_minutes_between(t, t - timedelta(hours=3)) == 0.0


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (_teh(2026, 10, 26, 10, 0), 120),  # just received
        (_teh(2026, 10, 26, 11, 59, 30), 1),  # 30 seconds left -> not yet breached
        (_teh(2026, 10, 26, 12, 0), 0),  # exactly 2 business hours -> breached
        (_teh(2026, 10, 26, 12, 0, 30), 0),  # 30 seconds over -> still 0, breached
        (_teh(2026, 10, 26, 13, 15), -75),
        (_teh(2026, 10, 27, 9, 30), -330),  # overnight does not count
    ],
)
def test_business_minutes_left(now: datetime, expected: int) -> None:
    assert business_minutes_left(_teh(2026, 10, 26, 10, 0), now, sla_hours=2) == expected


def test_calendar_payload_for_frontend() -> None:
    payload = calendar_payload()
    assert payload["utc_offset_minutes"] == 210
    assert payload["open"] == "09:00" and payload["close"] == "17:00"
    assert payload["workdays"] == [0, 1, 2, 3, 6]  # Sun, Mon, Tue, Wed, Sat (JS numbering)
    assert "2026-04-14" in payload["holidays"]


def test_frontend_calendar_fixture_matches_backend() -> None:
    """The dashboard's tests run against a copy of this calendar; keep them equal."""
    import json
    from pathlib import Path

    fixture = Path(__file__).resolve().parents[2] / "frontend" / "src" / "calendar.fixture.json"
    if not fixture.exists():
        pytest.skip("frontend not available")
    assert json.loads(fixture.read_text(encoding="utf-8")) == calendar_payload()
