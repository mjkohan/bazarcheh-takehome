from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from app.analysis import analyze, parse_now
from app.cli import main
from app.llm import LLMClient, LLMError

HEADER = "message_id,customer_id,channel,received_at,answered_at,subject,body,order_ref,severity_hint\n"


def _report(rows: str, now: str, **kwargs):
    return analyze(io.StringIO(HEADER + rows), now=parse_now(now), **kwargs)


def test_category_counts_use_unique_messages(sample_csv: Path) -> None:
    report = analyze(sample_csv, now=parse_now("2026-10-26T10:00:00Z"))
    assert report["total_unique_messages"] == 3
    assert sum(report["category_counts"].values()) == 3
    assert report["category_counts"]["delivery"] == 1
    assert report["category_counts"]["account"] == 1


def test_category_counts_always_list_every_category(sample_csv: Path) -> None:
    report = analyze(sample_csv, now=parse_now("2026-10-26T10:00:00Z"))
    assert list(report["category_counts"]) == [
        "delivery", "payment", "refund", "product_quality", "account", "other",
    ]
    assert report["category_counts"]["refund"] == 0


def test_cli_writes_output_schema(sample_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "out.json"
    assert main(["analyze", "--input", str(sample_csv), "--output", str(out),
                 "--now", "2026-10-26T12:00:00Z"]) == 0

    report = json.loads(out.read_text(encoding="utf-8"))
    assert set(report) == {"total_unique_messages", "category_counts",
                           "urgent_message_ids", "messages"}
    assert len(report["messages"]) == 4
    first = report["messages"][0]
    assert set(first) == {"message_id", "category", "is_urgent", "order_ref", "duplicate_of"}
    assert first["order_ref"] == "BZ-10234"
    assert report["messages"][2]["duplicate_of"] == "M001"
    assert report["urgent_message_ids"] == ["M002"]


def test_severity_comes_from_content_not_hint() -> None:
    rows = (
        # polite double charge, hint says low -> urgent
        "A,C1,email,2026-10-26T05:30:00Z,,Double charge,I was charged twice for order BZ-1.,,low\n"
        # shouting about a logo, hint says high -> not urgent
        "B,C2,email,2026-10-26T05:30:00Z,,URGENT!!!,THE LOGO IS CROOKED!!! FIX IT NOW!!!,,high\n"
    )
    report = _report(rows, "2026-10-26T12:00:00Z")
    assert report["urgent_message_ids"] == ["A"]


def test_resend_is_handled_when_the_original_was_answered() -> None:
    rows = (
        "R,C1,app,2026-10-26T06:00:00Z,,s,I was charged twice for order BZ-1.,,high\n"
        "O,C1,app,2026-10-26T05:30:00Z,2026-10-26T06:30:00Z,s,I was  charged twice for order BZ-1.,,high\n"
    )
    report = _report(rows, "2026-10-26T12:00:00Z")
    assert report["urgent_message_ids"] == []
    assert report["messages"][0]["duplicate_of"] == "O"
    assert report["total_unique_messages"] == 1


def test_resend_never_urgent_and_inherits_category() -> None:
    rows = (
        "O,C1,app,2026-10-26T05:30:00Z,,s,I was charged twice for order BZ-1.,,high\n"
        "R,C1,app,2026-10-26T06:00:00Z,,s,I was charged twice for order BZ-1.,,high\n"
    )
    messages = {m["message_id"]: m for m in _report(rows, "2026-10-26T12:00:00Z")["messages"]}
    assert messages["O"]["is_urgent"] and not messages["R"]["is_urgent"]
    assert messages["R"]["category"] == messages["O"]["category"] == "payment"


def test_jalali_answer_time_prevents_false_urgent() -> None:
    # answered 1405/08/04 09:45 Tehran = 2026-10-26T06:15Z
    rows = "A,C1,app,2026-10-26T05:30:00Z,۱۴۰۵/۰۸/۰۴ ۰۹:۴۵,s,I was charged twice for order BZ-1.,,low\n"
    assert _report(rows, "2026-10-26T12:00:00Z")["urgent_message_ids"] == []


def test_unparseable_received_time_is_listed_but_never_urgent() -> None:
    rows = "A,C1,app,soon,,s,I was charged twice for order BZ-1.,,high\n"
    report = _report(rows, "2026-10-26T12:00:00Z", include_details=True)
    assert len(report["messages"]) == 1
    assert report["urgent_message_ids"] == []
    assert any("unreadable received time" in w for w in report["warnings"])


def test_details_for_dashboard() -> None:
    rows = "A,C1,app,2026-10-26T07:30:00Z,,s,I was charged twice for order BZ-1.,,low\n"
    report = _report(rows, "2026-10-26T08:00:00Z", include_details=True)
    message = report["messages"][0]
    assert message["high_severity"] and message["needs_attention"]
    # received 11:00 Tehran, now 11:30 Tehran -> 90 business minutes left
    assert message["business_minutes_left"] == 90
    assert not message["is_urgent"]
    assert report["calendar"]["utc_offset_minutes"] == 210
    assert report["now"] == "2026-10-26T08:00:00Z"


def test_analysis_never_generates_drafts(sample_csv: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import app.drafts

    def boom(*_a: object, **_k: object) -> None:
        raise AssertionError("drafts must only be generated when Sara clicks")

    monkeypatch.setattr(app.drafts, "generate", boom)

    def llm_down(*_a: object, **_k: object) -> str:
        raise LLMError("connection refused")

    monkeypatch.setattr(LLMClient, "chat", llm_down)
    monkeypatch.setenv("LLM_BASE_URL", "http://llm.invalid/v1")
    monkeypatch.setenv("CACHE_DIR", str(sample_csv.parent / "cache"))
    report = analyze(sample_csv, now=parse_now("2026-10-26T12:00:00Z"), include_details=True)
    # the LLM being down still gives a complete report, classified by the rules
    assert report["urgent_message_ids"] == ["M002"]
    assert {m["classified_by"] for m in report["messages"]} == {"rules"}
    assert any("keyword rules" in w for w in report["warnings"])


def test_real_sample_export_runs(tmp_path: Path) -> None:
    export = Path(__file__).resolve().parents[2] / "data" / "messages_sample.csv"
    if not export.exists():
        pytest.skip("export files not available")
    out = tmp_path / "out.json"
    assert main(["analyze", "--input", str(export), "--output", str(out), "--now", "2026-08-24T07:00:00Z"]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert len(report["messages"]) == 652
    assert report["total_unique_messages"] == 652 - sum(m["duplicate_of"] is not None for m in report["messages"])
    assert sum(report["category_counts"].values()) == report["total_unique_messages"]
