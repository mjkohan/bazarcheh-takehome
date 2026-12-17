"""Loading the support-system CSV export into a DataFrame."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import IO

import jdatetime
import pandas as pd

from .config import TEHRAN_TZ
from .text import to_latin_digits

COLUMNS: list[str] = [
    "message_id",
    "customer_id",
    "channel",
    "received_at",
    "answered_at",
    "subject",
    "body",
    "order_ref",
    "severity_hint",
]

# Some rows carry Jalali (Solar Hijri) local Tehran time, in Persian or ASCII
# digits, e.g. "۱۴۰۵/۰۵/۲۳ ۱۱:۵۲" or "1405/05/23 11:52".
_JALALI = re.compile(
    r"^(\d{4})/(\d{1,2})/(\d{1,2})(?:[ T]+(\d{1,2}):(\d{2})(?::(\d{2}))?)?$"
)


def _parse_jalali(text: str) -> pd.Timestamp | None:
    match = _JALALI.match(text)
    if match is None:
        return None
    year, month, day, hour, minute, second = (int(g) if g else 0 for g in match.groups())
    try:
        gregorian = jdatetime.date(year, month, day).togregorian()
        local = datetime(gregorian.year, gregorian.month, gregorian.day, hour, minute, second,
                         tzinfo=TEHRAN_TZ)
    except ValueError:
        return None
    return pd.Timestamp(local).tz_convert("UTC")


def parse_timestamp(value: str | None) -> pd.Timestamp:
    """Parse one export timestamp into a tz-aware UTC Timestamp, or ``NaT``.

    ISO-8601 values without an offset are taken as UTC (the export format);
    Jalali values are Tehran local time.
    """
    text = to_latin_digits(str(value or "")).strip()
    if not text:
        return pd.NaT
    jalali = _parse_jalali(text)
    if jalali is not None:
        return jalali
    try:
        ts = pd.Timestamp(text)
    except ValueError:
        return pd.NaT
    if pd.isna(ts):
        return pd.NaT
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def parse_timestamps(values: pd.Series) -> pd.Series:
    """Vectorised :func:`parse_timestamp`; the result has dtype ``datetime64[ns, UTC]``."""
    return pd.to_datetime(values.map(parse_timestamp), utc=True)


def load_messages(source: str | Path | IO[bytes] | IO[str]) -> pd.DataFrame:
    """Read a support export and return one row per message, in file order.

    Rows without a message_id (blank lines) are skipped. Rows whose timestamps
    cannot be parsed are kept, with ``NaT``: the report must list every message
    in the export, and an unparseable time must never make a message urgent.
    """
    df = pd.read_csv(source, dtype=str, keep_default_na=False, encoding="utf-8-sig")

    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"export is missing columns: {', '.join(missing)}")

    df = df[COLUMNS].fillna("")
    for col in ("message_id", "customer_id", "channel", "order_ref", "severity_hint"):
        df[col] = df[col].str.strip()
    df["severity_hint"] = df["severity_hint"].str.lower()

    df = df[df["message_id"] != ""].copy()

    df["received_at"] = parse_timestamps(df["received_at"])
    df["answered_at"] = parse_timestamps(df["answered_at"])

    return df.reset_index(drop=True)
