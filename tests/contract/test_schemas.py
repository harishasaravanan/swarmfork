"""Contract tests for frozen schemas (contracts/*.json) and config.yaml (SAD §12.2)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS_DIR = ROOT / "contracts"

TRAIT_NAMES = [
    "price_sens",
    "tech_savvy",
    "risk_tol",
    "loyalty",
    "influence",
    "media_exposure",
]


def load_schema(name: str) -> dict:
    """Load a JSON schema from contracts/."""
    return json.loads((CONTRACTS_DIR / name).read_text(encoding="utf-8"))


def valid_event() -> dict:
    """Return a valid event payload conforming to event.schema.json."""
    return {
        "name": "Competitor drops transfer fee to zero",
        "type": "competitor",
        "description": "A rival fintech removes all transfer fees for 90 days.",
        "probability": 0.4,
        "magnitude": 0.7,
        "impact": {
            "price_sens": -0.8,
            "tech_savvy": 0.1,
            "risk_tol": 0.2,
            "loyalty": -0.5,
            "influence": 0.3,
            "media_exposure": 0.4,
        },
    }


def valid_autowin() -> dict:
    """Return a valid Auto-Win payload conforming to autowin.schema.json."""
    return {
        "revised_plan_text": "Exempt transfers under Rs 5000 and waive student accounts.",
        "launch_impact": {
            "magnitude": 0.5,
            "impact": {k: 0.1 for k in TRAIT_NAMES},
        },
        "shock_dampening": 0.35,
        "rationale": "Addresses price-sensitive backlash while capping mitigation at 50%.",
    }


def valid_bundle() -> dict:
    """Return a minimal valid bundle payload conforming to bundle.schema.json."""
    return {
        "schema_version": "1.0",
        "run_id": "run-test-001",
        "move": "Charge Rs 99/month for UPI transfers over Rs 5000",
        "preset": "tech",
        "mode": "template",
        "degraded": False,
        "degraded_reason": None,
        "config": {
            "seed": 42,
            "personas": 500,
            "depth": 3,
            "branching": 3,
            "gamma": 1.5,
            "lambda": 0.25,
            "beta": 1.3,
            "diffusion_steps": 2,
            "approval_threshold": 0.2,
            "churn_threshold": -0.4,
            "disaster_churn": 0.30,
            "churn_weight": 1.5,
            "mitigation_clamp": 0.5,
        },
        "personas": [
            {
                "id": 0,
                "segment": "early_adopter",
                "bio": "25-34 early adopter; high tech_savvy, low price_sens",
                "traits": {k: 0.5 for k in TRAIT_NAMES},
                "xy": [0.12, -0.34],
                "initial_stance": 0.3,
                "is_influencer": False,
            }
        ],
        "nodes": [
            {
                "id": "n0",
                "parent_id": None,
                "depth": 0,
                "event": valid_event(),
                "path_probability": 1.0,
                "metrics": {
                    "approval": 0.52,
                    "churn": 0.10,
                    "polarization": 0.24,
                    "value_r": 0.37,
                    "disaster": False,
                },
                "state": [0.3],
            }
        ],
        "plan_metrics": {
            "expected_value": 0.37,
            "worst_case": 0.37,
            "worst_path": ["n0"],
            "p_disaster": 0.0,
            "top_objections": [],
        },
        "labels": {
            "mode": "template",
            "assumptions": "Default parameters are documented assumptions, not measurements.",
        },
    }


def test_config_yaml_matches_sad_contract() -> None:
    """config.yaml must contain all required SAD §8.2 keys and default llm.mode=off."""
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    required_top = {
        "seed",
        "personas",
        "depth",
        "branching",
        "gamma",
        "lambda",
        "beta",
        "diffusion_steps",
        "approval_threshold",
        "churn_threshold",
        "disaster_churn",
        "churn_weight",
        "mitigation_clamp",
        "llm",
    }
    assert required_top.issubset(cfg.keys())
    assert cfg["llm"]["mode"] == "off"
    assert cfg["mitigation_clamp"] == 0.5


def test_event_schema_valid_and_invalid() -> None:
    """Validate event.schema.json accepts valid events and rejects malformed ones."""
    schema = load_schema("event.schema.json")
    ev = valid_event()
    jsonschema.validate(ev, schema)

    bad_type = {**ev, "type": "aliens"}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_type, schema)

    bad_name = {**ev, "name": "x" * 61}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_name, schema)

    bad_impact = {**ev, "impact": {**ev["impact"], "price_sens": 1.5}}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_impact, schema)


def test_autowin_schema_valid_and_clamp() -> None:
    """autowin.schema.json must enforce shock_dampening <= 0.5."""
    schema = load_schema("autowin.schema.json")
    aw = valid_autowin()
    jsonschema.validate(aw, schema)

    over_clamp = {**aw, "shock_dampening": 0.51}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(over_clamp, schema)


def test_bundle_schema_valid_and_invalid() -> None:
    """bundle.schema.json must accept valid bundles and require mode + degraded."""
    schema = load_schema("bundle.schema.json")
    bundle = valid_bundle()
    jsonschema.validate(bundle, schema)

    bad_mode = {**bundle, "mode": "magic"}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_mode, schema)

    missing_degraded = {k: v for k, v in bundle.items() if k != "degraded"}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(missing_degraded, schema)
