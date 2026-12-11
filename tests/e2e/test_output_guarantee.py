"""End-to-end degrade-ladder and output-guarantee tests (T5.3, SAD §4.3-4.4 & §2.5 R9)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from swarmfork.decision.autowin import apply_autowin
from swarmfork.futures.events import generate_events
from swarmfork.futures.templates import select_template_events
from swarmfork.llm.adapter import LLMAdapter, ProviderResponse
from swarmfork.llm.cache import RequestCache
from swarmfork.llm.meter import BudgetMeter
from swarmfork.orchestrator.bundle import rebuild_bundle_from_events, run_simulation

ROOT = Path(__file__).resolve().parents[2]
BUNDLE_SCHEMA = json.loads((ROOT / "contracts" / "bundle.schema.json").read_text(encoding="utf-8"))


def test_degrade_ladder_rungs_1_to_3(tmp_path: Path) -> None:
    """Verify live -> replay cache hit -> template fallback rungs explicitly."""
    move = "Charge Rs 99/month for UPI transfers over Rs 5000"
    sample_events = select_template_events(move, k=3, seed=42)
    cache = RequestCache(read_dirs=[tmp_path / "cache"], write_dir=tmp_path / "cache")

    # Rung 1: record live call into cache
    rec_adapter = LLMAdapter(
        mode="record",
        cache=cache,
        provider=lambda p, s: ProviderResponse(text=json.dumps(sample_events)),
    )
    r1 = generate_events(move, adapter=rec_adapter, seed=42)
    assert r1.mode == "live"
    assert r1.degraded is False

    # Rung 2: live mode fails/no provider, but cache exists -> replay cache hit
    # (LLMAdapter in live mode checks cache first before provider)
    hit_adapter = LLMAdapter(mode="live", cache=cache, provider=None)
    r2 = generate_events(move, adapter=hit_adapter, seed=42)
    assert r2.mode == "replay"
    assert r2.degraded is False

    # Rung 3: delete cache and kill provider -> falls back to template library
    for p in (tmp_path / "cache").glob("*.json"):
        p.unlink()

    def failing_provider(p: str, s: str) -> ProviderResponse:
        raise ConnectionError("network down")

    dead_adapter = LLMAdapter(mode="live", cache=cache, provider=failing_provider)
    r3 = generate_events(move, adapter=dead_adapter, seed=42)
    assert r3.mode == "template"
    assert r3.degraded is True
    assert len(r3.events) == 3


def test_output_guarantee_under_fault_injection(tmp_path: Path) -> None:
    """SAD §4.4: Kill LLM, corrupt event JSON, delete cache, and truncate node -> valid outputs."""
    runs_dir = tmp_path / "runs"
    empty_cache = RequestCache(
        read_dirs=[tmp_path / "empty_cache"],
        write_dir=tmp_path / "empty_cache",
    )

    # Faulty provider returns corrupt JSON while budget is tiny
    meter = BudgetMeter(max_usd=1.0)
    faulty_adapter = LLMAdapter(
        mode="live",
        cache=empty_cache,
        meter=meter,
        provider=lambda p, s: ProviderResponse(text="{CORRUPT_JSON!!!"),
    )

    bundle_out = tmp_path / "degraded_bundle.json"
    bundle = run_simulation(
        move="Charge Rs 99/month for UPI transfers over Rs 5000",
        preset="missing_preset_name",
        depth=2,
        seed=42,
        run_id="fault-run",
        runs_dir=runs_dir,
        bundle_out=bundle_out,
        adapter=faulty_adapter,
    )

    # Output guarantee: valid schema-conforming bundle, events.jsonl, and summary.md still exist.
    jsonschema.validate(bundle, BUNDLE_SCHEMA)
    assert bundle["degraded"] is True
    assert bundle["degraded_reason"] is not None
    assert bundle_out.is_file()

    run_dir = runs_dir / "fault-run"
    assert (run_dir / "events.jsonl").is_file()
    assert (run_dir / "bundle.json").is_file()
    assert (run_dir / "summary.md").is_file()

    # Truncate events.jsonl and verify partial rebuild still validates.
    lines = (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
    trunc = tmp_path / "trunc.jsonl"
    trunc.write_text("\n".join(lines[:4]) + "\n", encoding="utf-8")
    rebuilt = rebuild_bundle_from_events(trunc)
    jsonschema.validate(rebuilt, BUNDLE_SCHEMA)
    assert rebuilt["degraded"] is True

    # Auto-Win under failing adapter falls back to scripted mitigation cleanly.
    aw_bundle = apply_autowin(bundle, adapter=faulty_adapter)
    jsonschema.validate(aw_bundle, BUNDLE_SCHEMA)
    assert aw_bundle["autowin"]["mode"] == "scripted"
    assert aw_bundle["autowin"]["shock_dampening"] <= 0.5


def test_golden_replay_cache_and_five_bundles_present(tmp_path: Path) -> None:
    """After P5 assets build, golden cache hits offline replay and 5 bundles are < 5 MB."""
    golden_cache = ROOT / "cache" / "golden"
    bundles_dir = ROOT / "results" / "bundles"
    if not list(golden_cache.glob("*.json")):
        return  # Verified explicitly after scripts/build_p5_assets.py runs

    move = "Charge Rs 99/month for UPI transfers over Rs 5000"
    replay_adapter = LLMAdapter(
        mode="replay",
        cache=RequestCache(read_dirs=[golden_cache], write_dir=golden_cache),
    )
    bundle = run_simulation(
        move=move,
        preset="tech",
        depth=3,
        seed=42,
        run_id="test-replay-check",
        runs_dir=tmp_path / "runs",
        bundle_out=tmp_path / "replay_check.json",
        adapter=replay_adapter,
    )
    assert bundle["mode"] == "replay"
    assert bundle["degraded"] is False

    bundle_files = list(bundles_dir.glob("*.json"))
    assert len(bundle_files) >= 5
    for bf in bundle_files:
        assert bf.stat().st_size < 5 * 1024 * 1024
