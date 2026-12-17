from __future__ import annotations

import csv
from pathlib import Path

from app.predict import main


def test_predictions_file_format(sample_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "predictions.csv"
    assert main(["--input", str(sample_csv), "--output", str(out), "--now", "2026-10-26T12:00:00Z"]) == 0
    with out.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["message_id", "category", "is_urgent"]
    assert [r[0] for r in rows[1:]] == ["M001", "M002", "M003", "M004"]
    assert {r[2] for r in rows[1:]} <= {"true", "false"}
    assert rows[2] == ["M002", "payment", "true"]
