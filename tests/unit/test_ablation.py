"""Unit tests for Ablation A1 (and optional A2/A3) tables and plots (T4.5, SAD §7.11)."""

from __future__ import annotations

import csv
from pathlib import Path

from swarmfork.validate.ablation import run_ablation_a1


def test_ablation_a1_writes_csv_and_plot(tmp_path: Path) -> None:
    """Ablation A1 produces CSV rows for B1-B3 across all 3 systems plus a PNG plot."""
    out_csv = tmp_path / "ablation_a1.csv"
    out_png = tmp_path / "ablation_a1.png"

    summary = run_ablation_a1(
        backtest_json=Path("results/backtest.json"),
        out_csv=out_csv,
        out_png=out_png,
    )

    assert len(summary["rows"]) == 9  # 3 cases x 3 systems
    assert out_csv.is_file()
    assert out_png.is_file()
    assert out_png.stat().st_size > 1000

    with out_csv.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 9
    assert {r["system"] for r in rows} == {"single_shot_llm", "flat_crowd", "full_swarmfork"}
