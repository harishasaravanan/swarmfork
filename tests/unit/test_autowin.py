"""Unit and API tests for Auto-Win clamped mitigation rewriter (T4.1, SAD §7.8)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
from fastapi.testclient import TestClient

from swarmfork.decision.autowin import apply_autowin, clamp_autowin_proposal
from swarmfork.llm.adapter import LLMAdapter, ProviderResponse
from swarmfork.llm.cache import RequestCache
from swarmfork.orchestrator.api import create_app
from swarmfork.orchestrator.bundle import run_simulation

ROOT = Path(__file__).resolve().parents[2]
AUTOWIN_SCHEMA = json.loads(
    (ROOT / "contracts" / "autowin.schema.json").read_text(encoding="utf-8")
)
BUNDLE_SCHEMA = json.loads((ROOT / "contracts" / "bundle.schema.json").read_text(encoding="utf-8"))


def test_clamp_autowin_enforces_half_max_dampening() -> None:
    """Any LLM shock_dampening > 0.5 is clamped to <= 0.5 and validates autowin.schema.json."""
    raw = {
        "revised_plan_text": "Add free tier + proactive notice.",
        "launch_impact": {
            "magnitude": 0.45,
            "impact": {
                "price_sens": 0.2,
                "tech_savvy": 0.1,
                "risk_tol": 0.1,
                "loyalty": 0.3,
                "influence": 0.1,
                "media_exposure": 0.2,
            },
        },
        "shock_dampening": 0.92,
        "rationale": "Over-optimistic LLM proposal must be clamped.",
    }
    clamped = clamp_autowin_proposal(raw, mitigation_clamp=0.5)
    assert clamped["shock_dampening"] == 0.5
    jsonschema.validate(clamped, AUTOWIN_SCHEMA)


def test_apply_autowin_template_replays_same_futures_and_updates_bundle(tmp_path: Path) -> None:
    """Auto-Win picks a scripted template mitigation, replays same event names, and clamps."""
    bundle = run_simulation(
        move="Charge Rs 99/month for UPI transfers over Rs 5000",
        preset="campus",
        depth=2,
        mode="off",
        seed=42,
        run_id="aw-test",
        runs_dir=tmp_path / "runs",
        bundle_out=tmp_path / "aw_bundle.json",
    )
    updated = apply_autowin(bundle)
    jsonschema.validate(updated, BUNDLE_SCHEMA)

    aw = updated["autowin"]
    assert aw is not None
    assert aw["mode"] == "scripted"
    assert 0.0 <= aw["shock_dampening"] <= 0.5
    assert len(aw["nodes"]) == len(bundle["nodes"])

    # Exact same futures (child event names & probabilities) must be reused.
    for orig_n, aw_n in zip(bundle["nodes"][1:], aw["nodes"][1:]):
        assert orig_n["event"]["name"] == aw_n["event"]["name"]
        assert orig_n["path_probability"] == aw_n["path_probability"]

    assert aw["plan_metrics"]["expected_value"] >= bundle["plan_metrics"]["expected_value"]


def test_apply_autowin_with_stubbed_llm_clamps_and_falls_back(tmp_path: Path) -> None:
    """Stubbed LLM proposal is clamped to 0.5; malformed LLM output falls back to scripted."""
    bundle = run_simulation(
        move="Raise subscription fee by 20%",
        preset="tech",
        depth=2,
        mode="off",
        seed=42,
        run_id="aw-llm",
        runs_dir=tmp_path / "runs",
        bundle_out=tmp_path / "aw_llm.json",
    )

    over_optimistic = json.dumps(
        {
            "revised_plan_text": "Grandfather loyal members for 12 months.",
            "launch_impact": {
                "magnitude": 0.4,
                "impact": {
                    "price_sens": 0.1,
                    "tech_savvy": 0.1,
                    "risk_tol": 0.2,
                    "loyalty": 0.5,
                    "influence": 0.2,
                    "media_exposure": 0.3,
                },
            },
            "shock_dampening": 0.99,
            "rationale": "Protects loyal cohorts.",
        }
    )
    cache = RequestCache(read_dirs=[tmp_path / "c1"], write_dir=tmp_path / "c1")
    good_adapter = LLMAdapter(
        mode="record",
        cache=cache,
        provider=lambda p, s: ProviderResponse(text=over_optimistic),
    )
    res_llm = apply_autowin(bundle, adapter=good_adapter)
    assert res_llm["autowin"]["mode"] == "live"
    assert res_llm["autowin"]["shock_dampening"] == 0.5

    bad_cache = RequestCache(read_dirs=[tmp_path / "c2"], write_dir=tmp_path / "c2")
    bad_adapter = LLMAdapter(
        mode="record",
        cache=bad_cache,
        provider=lambda p, s: ProviderResponse(text="not json"),
    )
    res_fb = apply_autowin(bundle, adapter=bad_adapter)
    assert res_fb["autowin"]["mode"] == "scripted"
    assert res_fb["autowin"]["degraded"] is True


def test_api_autowin_endpoint_returns_variant(tmp_path: Path) -> None:
    """POST /api/autowin returns bundle with autowin variant populated."""
    app = create_app(runs_dir=tmp_path / "runs", bundles_dir=tmp_path / "bundles")
    client = TestClient(app)
    run_id = client.post(
        "/api/run",
        json={"move": "Charge Rs 99 fee", "preset": "tech", "depth": 2, "mode": "off", "seed": 42},
    ).json()["run_id"]

    aw_resp = client.post("/api/autowin", json={"run": run_id})
    assert aw_resp.status_code == 200
    data = aw_resp.json()
    assert data["autowin"] is not None
    assert data["autowin"]["shock_dampening"] <= 0.5
