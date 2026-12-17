from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd

from app.config import TEHRAN_TZ
from app.urgency import is_urgent, minutes_left, needs_attention

# Monday 2026-10-26, Tehran
RECEIVED = datetime(2026, 10, 26, 10, 0, tzinfo=TEHRAN_TZ)


def test_exactly_two_business_hours_is_urgent() -> None:
    assert is_urgent(True, RECEIVED, None, RECEIVED + timedelta(hours=2), 2)
    assert not is_urgent(True, RECEIVED, None, RECEIVED + timedelta(hours=1, minutes=59), 2)


def test_only_high_severity_is_urgent() -> None:
    assert not is_urgent(False, RECEIVED, None, RECEIVED + timedelta(hours=5), 2)


def test_answer_handles_the_message_even_if_late() -> None:
    now = RECEIVED + timedelta(hours=5)
    assert not is_urgent(True, RECEIVED, RECEIVED + timedelta(hours=4), now, 2)


def test_answer_after_now_does_not_count_yet() -> None:
    now = RECEIVED + timedelta(hours=3)
    assert is_urgent(True, RECEIVED, RECEIVED + timedelta(hours=4), now, 2)


def test_message_from_the_future_or_without_time_is_not_urgent() -> None:
    assert not needs_attention(True, RECEIVED + timedelta(hours=1), None, RECEIVED)
    assert not is_urgent(True, pd.NaT, None, RECEIVED, 2)
    assert minutes_left(pd.NaT, RECEIVED, 2) is None


def test_business_time_not_wall_clock() -> None:
    # Wednesday 16:30 -> Saturday 10:00 is 30 + 60 business minutes, not 2.7 days
    received = datetime(2026, 10, 28, 16, 30, tzinfo=TEHRAN_TZ)
    now = datetime(2026, 10, 31, 10, 0, tzinfo=TEHRAN_TZ)
    assert minutes_left(received, now, 2) == 30
    assert not is_urgent(True, received, None, now, 2)
