from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
import pytest

from app.ingest import load_messages, parse_timestamp

HEADER = "message_id,customer_id,channel,received_at,answered_at,subject,body,order_ref,severity_hint\n"


def _load(rows: str) -> pd.DataFrame:
    return load_messages(io.StringIO(HEADER + rows))


def test_loads_all_clean_rows(sample_csv: Path) -> None:
    df = load_messages(sample_csv)
    assert list(df["message_id"]) == ["M001", "M002", "M003", "M004"]
    assert "does not work" in df.loc[3, "body"]


def test_iso_timestamps_are_utc(sample_csv: Path) -> None:
    df = load_messages(sample_csv)
    assert df.loc[0, "received_at"] == pd.Timestamp("2026-10-26T08:00:00Z")
    assert str(df["received_at"].dt.tz) == "UTC"
    assert pd.isna(df.loc[1, "answered_at"])


def test_jalali_persian_digits_are_tehran_local_time() -> None:
    # 1405/05/23 = 2026-08-14; 11:52 Tehran (UTC+03:30) = 08:22 UTC
    assert parse_timestamp("۱۴۰۵/۰۵/۲۳ ۱۱:۵۲") == pd.Timestamp("2026-08-14T08:22:00Z")


def test_jalali_ascii_digits_are_tehran_local_time() -> None:
    assert parse_timestamp("1405/06/01 23:20") == pd.Timestamp("2026-08-23T19:50:00Z")


def test_real_row_jalali_received_before_iso_answer() -> None:
    # M4dc3e5a4 from messages_sample.csv: read as UTC the answer would precede the message.
    received = parse_timestamp("۱۴۰۵/۰۵/۲۳ ۰۶:۵۴")
    answered = parse_timestamp("2026-08-14T03:40:00Z")
    assert received < answered
    assert answered - received == pd.Timedelta(minutes=16)


def test_unparseable_values_are_nat() -> None:
    for value in ("", "   ", "yesterday", "1405/13/40 10:00", "2026-02-30T10:00:00Z"):
        assert pd.isna(parse_timestamp(value)), value


def test_jalali_answer_is_not_lost() -> None:
    df = _load("M1,C1,email,2026-08-14T05:36:00Z,۱۴۰۵/۰۵/۲۳ ۱۱:۵۲,s,b,,high\n")
    assert df.loc[0, "answered_at"] == pd.Timestamp("2026-08-14T08:22:00Z")


def test_blank_rows_skipped_and_bad_timestamps_kept() -> None:
    df = _load("   \nM1,C1,email,not-a-date,,s,b,,high\nM2, C2 ,app,2026-08-14T05:36:00Z,,s,b,,LOW\n")
    assert list(df["message_id"]) == ["M1", "M2"]
    assert pd.isna(df.loc[0, "received_at"])
    assert df.loc[1, "customer_id"] == "C2"
    assert df.loc[1, "severity_hint"] == "low"


def test_real_exports_parse_every_received_timestamp() -> None:
    data = Path(__file__).resolve().parents[2] / "data"
    if not (data / "messages_sample.csv").exists():
        pytest.skip("export files not available")
    # 655 / 334 data lines, minus one blank line and the rows without a message_id
    for name, rows in (("messages_sample.csv", 652), ("eval_messages.csv", 332)):
        df = load_messages(data / name)
        assert len(df) == rows
        assert df["received_at"].notna().all()
        # every non-empty answered_at in the exports is a valid timestamp
        raw = pd.read_csv(data / name, dtype=str, keep_default_na=False)
        raw = raw[raw["message_id"].str.strip() != ""]
        assert df["answered_at"].notna().sum() == (raw["answered_at"].str.strip() != "").sum()
