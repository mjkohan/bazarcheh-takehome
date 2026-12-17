"""Category and severity classification: LLM when configured, keyword rules otherwise."""
from __future__ import annotations

import pandas as pd

from .config import Settings
from .llm import LLMClient, MessageToClassify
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


def classify_frame(df: pd.DataFrame, settings: Settings) -> pd.DataFrame:
    """Return ``category``, ``high_severity`` and ``source`` for each row of ``df``."""
    rules = _rules_frame(df)
    if not settings.llm_base_url or df.empty:
        return rules

    client = LLMClient(settings)
    batch = [
        MessageToClassify(message_id=m, subject=s, body=b)
        for m, s, b in zip(df["message_id"], df["subject"], df["body"], strict=True)
    ]
    answers = client.classify(batch)
    out = rules.copy()
    for idx, message_id in zip(df.index, df["message_id"], strict=True):
        answer = answers.get(message_id)
        if answer is not None:
            out.loc[idx, ["category", "high_severity", "source"]] = [
                answer.category, answer.severity == "high", "llm",
            ]
    return out


def classify_messages(df: pd.DataFrame, settings: Settings) -> pd.Series:
    """Return a category per row of ``df``."""
    return classify_frame(df, settings)["category"]
