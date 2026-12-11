"""Unit tests for node-level crowd metrics (T1.4, SAD §7.3)."""

from __future__ import annotations

import numpy as np
import pytest

from swarmfork.crowd.metrics import compute_node_metrics


def test_node_metrics_exact_values() -> None:
    """Verify approval, churn, polarization, value_r, and disaster on known stances."""
    # 5 personas: 2 approve (> 0.2), 2 churn (< -0.4), 1 neutral (0.0)
    stances = np.array([0.5, 0.3, 0.0, -0.5, -0.8], dtype=np.float64)
    m = compute_node_metrics(stances)

    assert m["approval"] == pytest.approx(0.4, abs=1e-6)
    assert m["churn"] == pytest.approx(0.4, abs=1e-6)
    assert m["polarization"] == pytest.approx(float(np.std(stances)), abs=1e-4)
    # value_r = 0.4 - 1.5 * 0.4 = -0.2
    assert m["value_r"] == pytest.approx(-0.2, abs=1e-6)
    # churn = 0.4 > 0.30 -> disaster = True
    assert m["disaster"] is True


def test_disaster_threshold_boundary() -> None:
    """Disaster is strictly churn > 0.30 (0.30 exactly is False; 0.31 is True)."""
    # 10 personas: 3 churning (0.30) -> False
    s_30 = np.array([-0.5] * 3 + [0.3] * 7, dtype=np.float64)
    assert compute_node_metrics(s_30)["disaster"] is False

    # 100 personas: 31 churning (0.31) -> True
    s_31 = np.array([-0.5] * 31 + [0.3] * 69, dtype=np.float64)
    assert compute_node_metrics(s_31)["disaster"] is True


def test_node_metrics_empty_fallback() -> None:
    """Empty stance array returns safe zero metrics instead of raising."""
    m = compute_node_metrics(np.array([], dtype=np.float64))
    assert m == {
        "approval": 0.0,
        "churn": 0.0,
        "polarization": 0.0,
        "value_r": 0.0,
        "disaster": False,
    }
