"""Node-level crowd outcome metrics (SAD §7.3)."""

from __future__ import annotations

from typing import Any

import numpy as np


def compute_node_metrics(
    stances: np.ndarray,
    *,
    approval_threshold: float = 0.2,
    churn_threshold: float = -0.4,
    disaster_churn: float = 0.30,
    churn_weight: float = 1.5,
) -> dict[str, Any]:
    """Compute approval, churn, polarization, value R, and disaster flag for a node."""
    arr = np.asarray(stances, dtype=np.float64)
    if arr.size == 0:
        return {
            "approval": 0.0,
            "churn": 0.0,
            "polarization": 0.0,
            "value_r": 0.0,
            "disaster": False,
        }

    approval = float(np.mean(arr > approval_threshold))
    churn = float(np.mean(arr < churn_threshold))
    polarization = float(np.std(arr))
    value_r = approval - churn_weight * churn
    disaster = bool(churn > disaster_churn)

    return {
        "approval": round(approval, 6),
        "churn": round(churn, 6),
        "polarization": round(polarization, 6),
        "value_r": round(value_r, 6),
        "disaster": disaster,
    }
