from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from app.dedup import mark_duplicates, normalize_body
from app.ingest import load_messages


def _frame(rows: list[tuple[str, str, str, str]]) -> pd.DataFrame:
    ids, customers, bodies, times = zip(*rows, strict=True)
    return pd.DataFrame(
        {
            "message_id": ids,
            "customer_id": customers,
            "body": bodies,
            "received_at": pd.to_datetime(list(times), utc=True),
        }
    )


def test_normalize_body_whitespace_and_case() -> None:
    assert normalize_body("  Hello   THERE\n friend ") == normalize_body("hello there friend")


@pytest.mark.parametrize(
    ("a", "b"),
    [
        # real pairs from messages_sample.csv
        ("كالاهايي كه با تخفيف خريده شدن هم قابل مرجوع هستن؟",
         "کالاهایی که با تخفیف خریده شدن هم قابل مرجوع هستن؟"),
        ("The code  from your SMS does not apply to order BZ-359794. Can   you fix it?\t",
         "The code from your SMS does not apply to order BZ-359794. Can you fix it?"),
        ("سلام کالای مرجوعی به انبار رسیده", "سلام کالای مرج‌وعی به انبار رسیده"),
        ("اصلاً بالا نمیاد", "اصلاً بالا نمی‌اد"),
        ("کالای سفارش BZ-۴۱۸۱۹۱ رو پس دادم", "کالای سفارش BZ-418191 رو پس دادم"),
    ],
)
def test_resend_variants_are_the_same_text(a: str, b: str) -> None:
    assert normalize_body(a) == normalize_body(b)


def test_different_wording_is_not_a_resend() -> None:
    assert normalize_body("Where is my parcel?") != normalize_body("Where is my parcel??")


def test_resent_message_marked_as_duplicate(sample_csv: Path) -> None:
    df = load_messages(sample_csv)
    dups = mark_duplicates(df)
    assert dups.tolist() == [None, None, "M001", None]


def test_same_text_from_different_customers_is_not_duplicate() -> None:
    df = _frame([("A", "C1", "Where is my parcel?", "2026-10-26T08:00:00Z"),
                 ("B", "C2", "Where is my parcel?", "2026-10-26T08:05:00Z")])
    assert mark_duplicates(df).tolist() == [None, None]


def test_earliest_received_is_canonical_even_if_later_in_file() -> None:
    df = _frame([("LATE", "C1", "پولم رو پس بگیرم", "2026-08-21T17:53:00Z"),
                 ("EARLY", "C1", "پولم رو پس بگيرم", "2026-08-21T11:58:00Z")])
    assert mark_duplicates(df).tolist() == ["EARLY", None]


def test_customer_id_whitespace_and_case_ignored() -> None:
    df = _frame([("A", "c1 ", "same", "2026-10-26T08:00:00Z"),
                 ("B", "C1", "same", "2026-10-26T08:05:00Z")])
    assert mark_duplicates(df).tolist() == [None, "A"]


def test_empty_body_or_customer_never_grouped() -> None:
    df = _frame([("A", "C1", "", "2026-10-26T08:00:00Z"),
                 ("B", "C1", " ", "2026-10-26T08:05:00Z"),
                 ("C", "", "hi", "2026-10-26T08:00:00Z"),
                 ("D", "", "hi", "2026-10-26T08:05:00Z")])
    assert mark_duplicates(df).tolist() == [None, None, None, None]


def test_row_without_time_is_never_canonical_over_timed_row() -> None:
    df = _frame([("NOTIME", "C1", "same", "NaT"), ("TIMED", "C1", "same", "2026-10-26T08:00:00Z")])
    assert mark_duplicates(df).tolist() == ["TIMED", None]
