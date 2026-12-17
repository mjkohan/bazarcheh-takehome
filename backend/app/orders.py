"""Order reference extraction."""
from __future__ import annotations

import re

from .text import to_latin_digits

# "BZ-" + digits; tolerate case, spaces and other dash characters customers type.
ORDER_REF_PATTERN = re.compile(r"(?<![A-Za-z0-9])BZ\s*[-‐-―_]?\s*([0-9]+)", re.IGNORECASE)


def find_order_ref(text: str | None) -> str | None:
    """Return the first order reference in ``text`` as ``BZ-<ASCII digits>``.

    Customers sometimes type the number with Persian or Arabic-Indic digits
    (``BZ-۴۸۲۱۹``); those are normalized so the same order has one id.
    """
    if not text:
        return None
    match = ORDER_REF_PATTERN.search(to_latin_digits(text))
    if match is None:
        return None
    return f"BZ-{match.group(1)}"


def extract_order_ref(order_ref: str | None, body: str | None) -> str | None:
    """Prefer the explicit ``order_ref`` field; fall back to scanning the body."""
    return find_order_ref(order_ref) or find_order_ref(body)
