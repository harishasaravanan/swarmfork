"""Unit tests for pre-registered backtest scoring harness (T4.2-T4.3, SAD §7.9)."""

from __future__ import annotations

import json
from pathlib import Path

from swarmfork.validate.backtest import (
    load_case,
    read_manual_baseline,
    score_case_flat_crowd,
    score_case_full_swarmfork,
)

ROOT = Path(__file__).resolve().parents[2]


def test_case_files_exist_with_unverified_flags_and_authored_vectors() -> None:
    """All 3 pre-registered cases start unverified and carry coding-agent launch vectors."""
    for cid in ("B1", "B2", "B3"):
        case = load_case(cid)
        assert case["verified"] is False
        assert case["authored_by"] == "coding agent"
        assert "launch_event" in case
        assert len(case["trait_reasons"]) == 6


def test_manual_baseline_reports_not_run_when_null() -> None:
    """Baseline files with answer=null report mode='manual' and status='not run'."""
    for cid in ("B1", "B2", "B3"):
        base = read_manual_baseline(cid)
        assert base["mode"] == "manual"
        assert base["status"] == "not run"


def test_b1_dev_scores_cleanly_without_raising() -> None:
    """B1 dev case returns structured flat_crowd and full_swarmfork directional results."""
    case = load_case("B1")
    flat = score_case_flat_crowd(case)
    full = score_case_full_swarmfork(case)

    assert flat["mode"] == "template"
    assert full["mode"] == "template"
    assert flat["predicted_direction"] in ("positive", "negative", "neutral")
    assert full["predicted_direction"] in ("positive", "negative", "neutral")
    assert "median_delta_net_loyalty" in full
    assert "worst_branch" in full


def test_backtest_protocol_records_prereg_commit_hash() -> None:
    """results/backtest_protocol.md must reference the pre-registration commit hash."""
    text = (ROOT / "results" / "backtest_protocol.md").read_text(encoding="utf-8")
    assert "b9c69c0" in text
    assert json.loads((ROOT / "data" / "cases" / "B1.json").read_text())["case_id"] == "B1"
