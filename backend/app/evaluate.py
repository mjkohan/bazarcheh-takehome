"""Measure category and severity classification against the hand-labelled gold set.

    python -m app.evaluate --input ../data/messages_sample.csv --gold eval/gold_labels.csv
    python -m app.evaluate ... --mode llm      # needs LLM_* settings; uses the cache

Prints accuracy, per-category precision/recall, a confusion matrix, high-severity
precision/recall, and every disagreement so a person can judge it.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

import pandas as pd

from .config import CATEGORIES, get_settings
from .ingest import load_messages


@dataclass(frozen=True)
class Scores:
    n: int
    category_accuracy: float
    high_precision: float
    high_recall: float
    confusion: dict[tuple[str, str], int]
    errors: list[dict[str, object]]


def _ratio(num: int, den: int) -> float:
    return num / den if den else 1.0


def score(frame: pd.DataFrame) -> Scores:
    """``frame`` has gold ``category``/``high_severity`` and ``pred_*`` columns."""
    correct = frame["category"] == frame["pred_category"]
    tp = int((frame["high_severity"] & frame["pred_high"]).sum())
    fp = int((~frame["high_severity"] & frame["pred_high"]).sum())
    fn = int((frame["high_severity"] & ~frame["pred_high"]).sum())
    confusion = Counter(zip(frame["category"], frame["pred_category"], strict=True))
    wrong = frame[~correct | (frame["high_severity"] != frame["pred_high"])]
    errors = [
        {
            "message_id": r.message_id,
            "gold": f"{r.category}/{'high' if r.high_severity else '-'}",
            "pred": f"{r.pred_category}/{'high' if r.pred_high else '-'}",
            "text": f"{r.subject} | {r.body}"[:140],
        }
        for r in wrong.itertuples()
    ]
    return Scores(
        n=len(frame),
        category_accuracy=float(correct.mean()) if len(frame) else 1.0,
        high_precision=_ratio(tp, tp + fp),
        high_recall=_ratio(tp, tp + fn),
        confusion=dict(confusion),
        errors=errors,
    )


def load_gold(export: Path, gold: Path) -> pd.DataFrame:
    labels = pd.read_csv(gold, dtype=str)
    labels["high_severity"] = labels["high_severity"].str.lower().eq("true")
    messages = load_messages(export)
    frame = labels.merge(messages, on="message_id", how="left", validate="one_to_one")
    missing = frame["body"].isna()
    if missing.any():
        raise ValueError(f"gold ids not in export: {', '.join(frame.loc[missing, 'message_id'])}")
    return frame


def predict(frame: pd.DataFrame, mode: str) -> pd.DataFrame:
    from .classify import classify_frame  # local import: keeps --help fast

    settings = get_settings()
    if mode == "rules":
        settings = replace(settings, llm_base_url=None)
    elif not settings.llm_base_url:
        raise SystemExit("mode 'llm' needs LLM_BASE_URL (and usually LLM_API_KEY, LLM_MODEL)")
    result = classify_frame(frame, settings)
    if result.attrs.get("llm_stats"):
        print(f"LLM usage: {result.attrs['llm_stats']}")
    return frame.assign(pred_category=result["category"], pred_high=result["high_severity"].astype(bool))


def _report(name: str, s: Scores, verbose: bool) -> None:
    print(f"\n== {name}: n={s.n}")
    print(f"category accuracy   {s.category_accuracy:6.1%}")
    print(f"high-sev precision  {s.high_precision:6.1%}")
    print(f"high-sev recall     {s.high_recall:6.1%}")
    if verbose:
        print("\nconfusion (rows = gold, columns = predicted)")
        header = "".join(f"{c[:8]:>9}" for c in CATEGORIES)
        print(f"{'':16}{header}")
        for gold in CATEGORIES:
            row = "".join(f"{s.confusion.get((gold, p), 0):>9}" for p in CATEGORIES)
            print(f"{gold:16}{row}")
        print("\ndisagreements")
        for e in s.errors:
            print(f"  {e['message_id']}  gold={e['gold']:<22} pred={e['pred']:<22} {e['text']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.evaluate", description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, required=True, help="export the gold ids come from")
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--mode", choices=("rules", "llm"), default="rules")
    parser.add_argument("--quiet", action="store_true", help="only the summary numbers")
    args = parser.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    frame = predict(load_gold(args.input, args.gold), args.mode)
    for split in ("random", "hard", "holdout"):
        part = frame[frame["split"] == split]
        if len(part):
            _report(f"{args.mode} / {split}", score(part), verbose=not args.quiet)
    return 0


if __name__ == "__main__":
    sys.exit(main())
