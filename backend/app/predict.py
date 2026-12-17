"""Write predictions.csv (message_id,category,is_urgent) for an export.

    python -m app.predict --input ../data/eval_messages.csv \
        --output ../predictions.csv --now 2026-04-15T07:00:00Z

Same pipeline as the CLI report: one row per message in the export, resends
included (they take the original's category and are never urgent).
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from .analysis import analyze, parse_now


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.predict", description=__doc__.splitlines()[0])
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--now", required=True, help="export time, ISO-8601 UTC")
    args = parser.parse_args(argv)

    report = analyze(args.input, now=parse_now(args.now), include_details=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["message_id", "category", "is_urgent"])
        for m in report["messages"]:
            writer.writerow([m["message_id"], m["category"], "true" if m["is_urgent"] else "false"])
    sources = {m["classified_by"] for m in report["messages"]}
    print(f"wrote {args.output}: {len(report['messages'])} rows, "
          f"{len(report['urgent_message_ids'])} urgent, classified by {', '.join(sorted(sources))}")
    for warning in report["warnings"]:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
