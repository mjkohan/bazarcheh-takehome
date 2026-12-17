"""Category and severity classification: LLM when configured, keyword rules otherwise."""
from __future__ import annotations

from dataclasses import asdict

import pandas as pd

from .config import Settings
from .llm import ClassificationCache, ClassifyStats, LLMClient, MessageToClassify
from .rules import classify_rules


def classify_keywords(subject: str, body: str) -> str:
    """Category from the keyword rules (kept for callers that only need the category)."""
    return classify_rules(subject, body).category


def _rules_frame(df: pd.DataFrame) -> pd.DataFrame:
    results = [classify_rules(s, b) for s, b in zip(df["subject"], df["body"], strict=True)]
    return pd.DataFrame(
        {
            "category": [r.category for r in results],
            "high_severity": [r.high_severity for r in results],
            "source": "rules",
        },
        index=df.index,
    )


def classify_with_stats(
    df: pd.DataFrame, settings: Settings, client: LLMClient | None = None
) -> tuple[pd.DataFrame, ClassifyStats | None]:
    """Return ``category``/``high_severity``/``source`` per row, plus LLM usage stats.

    Every row the LLM does not answer (not configured, quota, bad reply) keeps
    the rules result, so the analysis always completes.
    """
    out = _rules_frame(df)
    if df.empty or (client is None and not settings.llm_base_url):
        return out, None

    client = client or LLMClient(settings)
    cache_path = settings.cache_dir / "llm_classify.json" if settings.cache_dir else None
    batch = [
        MessageToClassify(message_id=m, subject=s, body=b)
        for m, s, b in zip(df["message_id"], df["subject"], df["body"], strict=True)
    ]
    answers, stats = client.classify(batch, ClassificationCache(cache_path))
    for idx, message_id in zip(df.index, df["message_id"], strict=True):
        answer = answers.get(message_id)
        if answer is not None:
            out.at[idx, "category"] = answer.category
            out.at[idx, "high_severity"] = answer.high_severity
            out.at[idx, "source"] = "llm"
    out["high_severity"] = out["high_severity"].astype(bool)
    return out, stats


def classify_frame(df: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    frame, stats = classify_with_stats(df, settings)
    frame.attrs["llm_stats"] = asdict(stats) if stats else None
    return frame


def classify_messages(df: pd.DataFrame, settings: Settings) -> pd.Series:
    """Return a category per row of ``df``."""
    return classify_frame(df, settings)["category"]
