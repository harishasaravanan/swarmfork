"""Unit tests for sensitivity sweep and stability metrics (T4.4, SAD §7.10)."""

from __future__ import annotations

import json
from pathlib import Path

from swarmfork.validate.sensitivity import run_sensitivity


def test_sensitivity_sweep_reports_stability_and_plot(tmp_path: Path) -> None:
    """Sensitivity sweep runs N perturbed simulations and writes JSON, MD, and PNG."""
    out_json = tmp_path / "sensitivity.json"
    out_md = tmp_path / "sensitivity.md"
    out_png = tmp_path / "sensitivity.png"

    report = run_sensitivity(
        move="Charge Rs 99/month for UPI transfers over Rs 5000",
        preset="tech",
        n_runs=10,
        depth=2,
        seed=42,
        out_json=out_json,
        out_md=out_md,
        out_png=out_png,
    )

    assert report["mode"] == "template"
    assert report["n_runs"] == 10
    assert 0.0 <= report["direction_stability_pct"] <= 100.0
    assert 0.0 <= report["top_plan_stability_pct"] <= 100.0
    assert -1.0 <= report["mean_kendall_tau"] <= 1.0
    assert len(report["expected_values"]) == 10

    assert out_json.is_file()
    assert out_md.is_file()
    assert out_png.is_file()
    assert out_png.stat().st_size > 1000
    assert json.loads(out_json.read_text(encoding="utf-8"))["n_runs"] == 10
