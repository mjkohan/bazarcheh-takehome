"""Duplicate detection: the same customer resending the same text."""
from __future__ import annotations

import re

import pandas as pd

from .text import normalize_text

_ANY_SPACE = re.compile(r"\s+")


def normalize_body(text: str) -> str:
    """Canonical form of a message body used for duplicate comparison.

    Uses the shared normalizer, so Arabic/Persian letter variants, digit
    scripts and case do not hide a resend, then drops every space: the exports
    contain resends where a space or zero-width non-joiner was added or lost
    inside a word ("مرجوعی" / "مرج وعی", "نمی‌شه" / "نمیشه").
    """
    return _ANY_SPACE.sub("", normalize_text(text))


def dedup_key(customer_id: str, body: str) -> str | None:
    """Grouping key, or ``None`` when there is nothing to compare."""
    customer = (customer_id or "").strip().casefold()
    text = normalize_body(body)
    if not customer or not text:
        return None
    return f"{customer}|{text}"


def mark_duplicates(df: pd.DataFrame) -> pd.Series:
    """Return a Series (aligned to ``df``) with the canonical message_id for
    duplicates and ``None`` for canonical messages.

    The earliest received message in each group is canonical (export file
    order is not time order); rows without a received time sort last, and
    ties keep file order.
    """
    keys = [dedup_key(c, b) for c, b in zip(df["customer_id"], df["body"], strict=True)]
    order = df.assign(_key=keys, _pos=range(len(df))).sort_values(
        ["received_at", "_pos"], kind="stable", na_position="last"
    )

    canonical_for_key: dict[str, str] = {}
    duplicate_of: dict[object, str | None] = {}
    for idx, key, message_id in zip(order.index, order["_key"], order["message_id"], strict=True):
        if key is not None and key in canonical_for_key:
            duplicate_of[idx] = canonical_for_key[key]
        else:
            if key is not None:
                canonical_for_key[key] = message_id
            duplicate_of[idx] = None

    return pd.Series([duplicate_of[i] for i in df.index], index=df.index, dtype=object)
