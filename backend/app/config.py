"""Runtime configuration, read from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import timedelta, timezone
from pathlib import Path

CATEGORIES: tuple[str, ...] = (
    "delivery",
    "payment",
    "refund",
    "product_quality",
    "account",
    "other",
)

# Iran has not observed daylight saving time since 2022, so Tehran is a fixed UTC+03:30.
TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30), "Asia/Tehran")


@dataclass(frozen=True)
class Settings:
    urgent_sla_business_hours: float = 2.0
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 30.0
    # Classification: messages per request, and a hard cap on requests per analysis.
    llm_batch_size: int = 20
    llm_max_requests: int = 40
    # Drafts must answer quickly (the QA contract says: do not hang).
    llm_draft_timeout_seconds: float = 20.0
    # Reasoning models (e.g. GLM on OpenRouter) can spend the whole token budget
    # thinking and return no answer. When set, sent as {"reasoning": {"effort": ...}}.
    llm_reasoning_effort: str | None = None
    # LLM answers are cached on disk, so the same text is never classified twice.
    cache_dir: Path | None = None


def _optional(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or None


def _default_cache_dir() -> Path:
    # /data is the volume mounted into the container; fall back to a local folder.
    data = Path("/data")
    return data / ".cache" if data.is_dir() else Path(".cache")


def get_settings() -> Settings:
    cache = _optional("CACHE_DIR")
    return Settings(
        urgent_sla_business_hours=float(os.environ.get("URGENT_SLA_BUSINESS_HOURS", "2")),
        llm_base_url=_optional("LLM_BASE_URL"),
        llm_api_key=_optional("LLM_API_KEY"),
        llm_model=_optional("LLM_MODEL") or "gpt-4o-mini",
        llm_timeout_seconds=float(os.environ.get("LLM_TIMEOUT_SECONDS", "30")),
        llm_batch_size=max(1, int(os.environ.get("LLM_BATCH_SIZE", "20"))),
        llm_max_requests=max(0, int(os.environ.get("LLM_MAX_REQUESTS", "40"))),
        llm_draft_timeout_seconds=float(os.environ.get("LLM_DRAFT_TIMEOUT_SECONDS", "20")),
        llm_reasoning_effort=_optional("LLM_REASONING_EFFORT"),
        cache_dir=Path(cache) if cache else _default_cache_dir(),
    )
