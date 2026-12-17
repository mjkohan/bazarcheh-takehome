"""Urgency rule for the support dashboard."""
from __future__ import annotations

from datetime import datetime

import pandas as pd

from .sla import business_minutes_left


def _missing(value: object) -> bool:
    return value is None or bool(pd.isna(value))


def is_answered(answered_at: datetime | None, now: datetime) -> bool:
    """Answered at or before ``now``. A later answer does not exist yet at ``now``."""
    return not _missing(answered_at) and answered_at <= now  # type: ignore[operator]


def needs_attention(
    high_severity: bool, received_at: datetime | None, answered_at: datetime | None, now: datetime
) -> bool:
    """High severity, already received and not yet answered at ``now``."""
    if not high_severity or _missing(received_at) or received_at > now:  # type: ignore[operator]
        return False
    return not is_answered(answered_at, now)


def minutes_left(received_at: datetime | None, now: datetime, sla_hours: float) -> int | None:
    """Business minutes until the promise breaks (``<= 0`` = breached); None without a time."""
    if _missing(received_at):
        return None
    return business_minutes_left(received_at, now, sla_hours)  # type: ignore[arg-type]


def is_urgent(
    high_severity: bool,
    received_at: datetime | None,
    answered_at: datetime | None,
    now: datetime,
    sla_hours: float,
) -> bool:
    """Urgent = high severity, unanswered at ``now``, and at least ``sla_hours``
    business hours old (exactly the SLA already counts).

    Severity comes from the message content (see app.rules / app.llm), not from
    the export's severity_hint, which does not match the content.
    """
    if not needs_attention(high_severity, received_at, answered_at, now):
        return False
    left = minutes_left(received_at, now, sla_hours)
    return left is not None and left <= 0
