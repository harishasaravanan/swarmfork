"""Unit tests for plan-level tree aggregation metrics (T2.4, SAD §7.7)."""

from __future__ import annotations

import pytest

from swarmfork.crowd.personas import TRAIT_NAMES
from swarmfork.decision.metrics import compute_plan_metrics, persona_reason


def _make_persona(pid: int, segment: str, price_sens: float, loyalty: float) -> dict:
    traits = {t: 0.5 for t in TRAIT_NAMES}
    traits["price_sens"] = price_sens
    traits["loyalty"] = loyalty
    return {
        "id": pid,
        "segment": segment,
        "bio": f"Persona {pid}",
        "traits": traits,
        "xy": [0.0, 0.0],
        "initial_stance": 0.2,
        "is_influencer": False,
    }


def test_plan_metrics_on_hand_built_tree() -> None:
    """Verify exact expected_value, worst_case, worst_path, p_disaster, and top_objections."""
    personas = [
        _make_persona(0, "students", price_sens=0.9, loyalty=0.1),
        _make_persona(1, "students", price_sens=0.85, loyalty=0.2),
        _make_persona(2, "prosumer", price_sens=0.2, loyalty=0.9),
    ]
    nodes = [
        {
            "id": "n0",
            "parent_id": None,
            "depth": 0,
            "event": {"name": "Launch"},
            "path_probability": 1.0,
            "metrics": {"approval": 0.6, "churn": 0.1, "polarization": 0.2, "value_r": 0.45,
                        "disaster": False},
            "state": [0.2, 0.2, 0.4],
        },
        {
            "id": "n1",
            "parent_id": "n0",
            "depth": 1,
            "event": {"name": "Rival cuts fee"},
            "path_probability": 0.25,
            "metrics": {"approval": 0.1, "churn": 0.5, "polarization": 0.4, "value_r": -0.65,
                        "disaster": True},
            "state": [-0.7, -0.6, 0.3],
        },
        {
            "id": "n2",
            "parent_id": "n0",
            "depth": 1,
            "event": {"name": "Press neutral"},
            "path_probability": 0.50,
            "metrics": {"approval": 0.5, "churn": 0.1, "polarization": 0.2, "value_r": 0.35,
                        "disaster": False},
            "state": [0.1, 0.2, 0.5],
        },
        {
            "id": "n3",
            "parent_id": "n0",
            "depth": 1,
            "event": {"name": "Loyalty hype"},
            "path_probability": 0.25,
            "metrics": {"approval": 0.8, "churn": 0.0, "polarization": 0.1, "value_r": 0.80,
                        "disaster": False},
            "state": [0.6, 0.7, 0.8],
        },
    ]

    pm = compute_plan_metrics(nodes, personas)
    # expected = 0.25*(-0.65) + 0.50*(0.35) + 0.25*(0.80) = -0.1625 + 0.175 + 0.20 = 0.2125
    assert pm["expected_value"] == pytest.approx(0.2125, abs=1e-5)
    assert pm["worst_case"] == pytest.approx(-0.65, abs=1e-5)
    assert pm["worst_path"] == ["n0", "n1"]
    assert pm["p_disaster"] == pytest.approx(0.25, abs=1e-5)
    assert len(pm["top_objections"]) >= 1
    assert pm["top_objections"][0]["segment"] == "students"
    assert pm["top_objections"][0]["count"] == 2


def test_plan_metrics_empty_nodes_fallback() -> None:
    """Empty node list returns valid zeroed fallback instead of raising."""
    pm = compute_plan_metrics([], [])
    assert pm["expected_value"] == 0.0
    assert pm["worst_case"] == 0.0
    assert pm["worst_path"] == []
    assert pm["p_disaster"] == 0.0
    assert pm["top_objections"] == []


def test_persona_reason_covers_churn_neutral_and_approve() -> None:
    """persona_reason produces deterministic readable text for any stance bucket."""
    p = _make_persona(0, "students", price_sens=0.92, loyalty=0.15)
    r_neg = persona_reason(p, -0.7, {"name": "Rival zero-fee tier"})
    r_mid = persona_reason(p, 0.0)
    r_pos = persona_reason(p, 0.6)
    assert "churn" in r_neg.lower() or "opposes" in r_neg.lower()
    assert "undecided" in r_mid.lower() or "neutral" in r_mid.lower()
    assert "supports" in r_pos.lower() or "approves" in r_pos.lower()
