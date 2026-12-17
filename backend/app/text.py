"""Text normalization shared by dedup, order extraction and the rules.

Exports mix Persian typed on different keyboards (Arabic ``ي``/``ك`` vs
Persian ``ی``/``ک``), zero-width non-joiners, and Persian or Arabic-Indic
digits. Everything that compares or searches text goes through here so the
same message always looks the same.
"""
from __future__ import annotations

import re
import unicodedata

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_LETTERS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ـ": None})
# ZWNJ/ZWJ become a space (a word separator); direction marks and BOM vanish.
_INVISIBLE = str.maketrans({"‌": " ", "‍": " ", "‎": None, "‏": None, "﻿": None})
_WHITESPACE = re.compile(r"\s+")


def to_latin_digits(text: str) -> str:
    """Replace Persian and Arabic-Indic digits with ASCII digits."""
    return (text or "").translate(_DIGITS)


def normalize_text(text: str | None) -> str:
    """Canonical form for comparing and searching message text.

    NFKC, Persian letter variants unified, digits to ASCII, zero-width
    characters removed, whitespace collapsed, trimmed and case-folded.
    """
    text = unicodedata.normalize("NFKC", text or "")
    text = text.translate(_LETTERS).translate(_DIGITS).translate(_INVISIBLE)
    return _WHITESPACE.sub(" ", text).strip().casefold()
