from __future__ import annotations

import pytest

from app.orders import extract_order_ref, find_order_ref


def test_order_ref_from_field() -> None:
    assert extract_order_ref("BZ-48219", "") == "BZ-48219"


def test_order_ref_from_body_when_field_empty() -> None:
    assert extract_order_ref("", "my order bz-77310 is late") == "BZ-77310"
    assert extract_order_ref("", "no order mentioned") is None


def test_field_wins_over_body() -> None:
    assert extract_order_ref("BZ-1", "about BZ-2") == "BZ-1"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("BZ-۴۹۵۴۷۴", "BZ-495474"),  # Persian digits (real eval row)
        ("سفارش BZ-٩٧٧١٦١ که لغو شد", "BZ-977161"),  # Arabic-Indic digits
        ("order BZ 12345 please", "BZ-12345"),
        ("order BZ–12345", "BZ-12345"),  # en dash
        ("(bz-555)", "BZ-555"),
        ("ABZ-123 is not an order", None),
        ("BZ- only", None),
    ],
)
def test_find_order_ref_variants(text: str, expected: str | None) -> None:
    assert find_order_ref(text) == expected


def test_garbage_field_falls_back_to_body() -> None:
    assert extract_order_ref("n/a", "سفارش BZ-۱۲۳ نرسیده") == "BZ-123"
