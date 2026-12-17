"""End-to-end analysis pipeline shared by the API and the CLI."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import IO, Any

import pandas as pd

from .classify import classify_frame
from .config import CATEGORIES, Settings, get_settings
from .dedup import mark_duplicates
from .ingest import load_messages
from .orders import extract_order_ref
from .sla import calendar_payload
from .urgency import is_urgent, minutes_left, needs_attention


def parse_now(value: str | None) -> datetime:
    if not value:
        return datetime.now(UTC)
    ts = pd.Timestamp(value)
    if pd.isna(ts):
        raise ValueError(f"not a timestamp: {value!r}")
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    return ts.tz_convert("UTC").to_pydatetime()


def _iso(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    return pd.Timestamp(value).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _group_answered_at(df: pd.DataFrame) -> pd.Series:
    """Earliest answer anywhere in a resend group, for each row.

    A resend is the same message: once any copy is answered, the message is
    handled. (Some resends even carry the original's answer time.)
    """
    group = df["duplicate_of"].where(df["duplicate_of"].notna(), df["message_id"])
    return df["answered_at"].groupby(group).transform("min")


def enrich(df: pd.DataFrame, now: datetime, settings: Settings) -> pd.DataFrame:
    """Add order_ref, duplicate_of, category, high_severity, needs_attention,
    business_minutes_left and is_urgent columns."""
    df = df.copy()
    df["order_ref"] = [
        extract_order_ref(o, b) for o, b in zip(df["order_ref"], df["body"], strict=True)
    ]
    df["duplicate_of"] = mark_duplicates(df)
    df["answered_at"] = _group_answered_at(df)

    canonical = df["duplicate_of"].isna()
    classified = classify_frame(df[canonical], settings)
    df.attrs["llm_stats"] = classified.attrs.get("llm_stats")
    by_id = classified.set_index(df.loc[canonical, "message_id"])
    by_id = by_id[~by_id.index.duplicated()]  # tolerate a repeated message_id in the export
    original = df["duplicate_of"].where(~canonical, df["message_id"])
    for column in ("category", "high_severity"):
        df[column] = original.map(by_id[column]).to_numpy()
    df["classified_by"] = original.map(by_id["source"]).to_numpy()
    df["high_severity"] = df["high_severity"].astype(bool)

    sla = settings.urgent_sla_business_hours
    df["needs_attention"] = [
        bool(c) and needs_attention(h, r, a, now)
        for c, h, r, a in zip(canonical, df["high_severity"], df["received_at"], df["answered_at"],
                              strict=True)
    ]
    df["business_minutes_left"] = [
        minutes_left(r, now, sla) if attention else None
        for attention, r in zip(df["needs_attention"], df["received_at"], strict=True)
    ]
    df["is_urgent"] = [
        bool(c) and is_urgent(h, r, a, now, sla)
        for c, h, r, a in zip(canonical, df["high_severity"], df["received_at"], df["answered_at"],
                              strict=True)
    ]
    return df


def build_report(df: pd.DataFrame, include_details: bool = False) -> dict[str, Any]:
    """The CLI report. ``include_details`` adds the fields the dashboard needs."""
    unique = df[df["duplicate_of"].isna()]
    counts = unique["category"].value_counts()

    messages: list[dict[str, Any]] = []
    for row in df.itertuples(index=False):
        item: dict[str, Any] = {
            "message_id": row.message_id,
            "category": row.category,
            "is_urgent": bool(row.is_urgent),
            "order_ref": row.order_ref,
            "duplicate_of": row.duplicate_of,
        }
        if include_details:
            left = row.business_minutes_left
            item.update(
                {
                    "customer_id": row.customer_id,
                    "channel": row.channel,
                    "received_at": _iso(row.received_at),
                    "answered_at": _iso(row.answered_at),
                    "subject": row.subject,
                    "body": row.body,
                    "high_severity": bool(row.high_severity),
                    "severity_hint": row.severity_hint or None,
                    "needs_attention": bool(row.needs_attention),
                    "business_minutes_left": None if left is None or pd.isna(left) else int(left),
                    "classified_by": row.classified_by,
                }
            )
        messages.append(item)

    return {
        "total_unique_messages": int(len(unique)),
        "category_counts": {cat: int(counts.get(cat, 0)) for cat in CATEGORIES},
        "urgent_message_ids": sorted(unique.loc[unique["is_urgent"], "message_id"].tolist()),
        "messages": messages,
    }


def data_warnings(df: pd.DataFrame) -> list[str]:
    """Plain-language notes on anything that makes the numbers less certain."""
    notes: list[str] = []
    no_time = int(df["received_at"].isna().sum())
    if no_time:
        notes.append(f"{no_time} message(s) have an unreadable received time and are never marked urgent.")
    stats = df.attrs.get("llm_stats")
    if stats and stats.get("failed"):
        notes.append(
            f"{stats['failed']} message(s) were classified by keyword rules because the LLM did not "
            f"answer ({stats.get('error') or 'unknown error'})."
        )
    return notes


def analyze(
    source: str | Path | IO[bytes] | IO[str],
    now: datetime | None = None,
    settings: Settings | None = None,
    include_details: bool = False,
) -> dict[str, Any]:
    settings = settings or get_settings()
    now = now or datetime.now(UTC)
    df = enrich(load_messages(source), now, settings)
    report = build_report(df, include_details=include_details)
    if include_details:
        report.update(
            {
                "now": _iso(now),
                "sla_business_hours": settings.urgent_sla_business_hours,
                "calendar": calendar_payload(),
                "warnings": data_warnings(df),
                "llm_usage": df.attrs.get("llm_stats"),
            }
        )
    return report
