from __future__ import annotations

from app.text import normalize_text, to_latin_digits


def test_persian_and_arabic_digits_become_ascii() -> None:
    assert to_latin_digits("BZ-۴۹۵۴۷۴ / ٣٢١") == "BZ-495474 / 321"


def test_arabic_letter_variants_match_persian() -> None:
    assert normalize_text("كالاهايي كه") == normalize_text("کالاهایی که")


def test_zwnj_and_whitespace_are_unified() -> None:
    assert normalize_text("می‌خوام  پولم\tرو") == normalize_text("می خوام پولم رو")


def test_case_and_edges() -> None:
    assert normalize_text("  Hello   THERE\n friend ") == "hello there friend"
    assert normalize_text(None) == ""
