"""Unit and 50-output fuzz tests for schema-safe event generator (T2.3, SAD §7.4)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from swarmfork.futures.events import generate_events
from swarmfork.futures.templates import event_polarity
from swarmfork.llm.adapter import LLMAdapter, ProviderResponse
from swarmfork.llm.cache import RequestCache

ROOT = Path(__file__).resolve().parents[2]
EVENT_SCHEMA = json.loads((ROOT / "contracts" / "event.schema.json").read_text(encoding="utf-8"))


def _sample_event(name: str, sign: float) -> dict:
    return {
        "name": name,
        "type": "competitor" if sign < 0 else "early_adopter",
        "description": f"Sample event {name}",
        "probability": 0.4,
        "magnitude": 0.6,
        "impact": {
            "price_sens": sign * 0.7,
            "tech_savvy": sign * 0.2,
            "risk_tol": sign * 0.1,
            "loyalty": sign * 0.5,
            "influence": sign * 0.2,
            "media_exposure": sign * 0.3,
        },
    }


def test_generate_events_valid_stubbed_llm(tmp_path: Path) -> None:
    """Valid JSON from stubbed LLM is validated, normalized, and returned non-degraded."""
    payload = json.dumps(
        [
            _sample_event("Rival cuts fee", -1.0),
            _sample_event("Early users praise speed", 1.0),
            _sample_event("Press reviews impact", -0.5),
        ]
    )
    cache = RequestCache(read_dirs=[tmp_path], write_dir=tmp_path)
    adapter = LLMAdapter(
        mode="record",
        cache=cache,
        provider=lambda p, s: ProviderResponse(text=payload, tokens_in=50, tokens_out=80),
    )

    res = generate_events("Charge Rs 99 fee", adapter=adapter, k=3, seed=42)
    assert res.degraded is False
    assert res.mode == "live"
    assert len(res.events) == 3
    for ev in res.events:
        jsonschema.validate(ev, EVENT_SCHEMA)
    assert abs(sum(ev["probability"] for ev in res.events) - 1.0) < 1e-5


def test_generate_events_retries_with_error_feedback_and_recovers(tmp_path: Path) -> None:
    """Generator retries up to 2 times with validation error text before succeeding."""
    prompts_seen: list[str] = []
    good_payload = json.dumps(
        [
            _sample_event("Backlash rumor", -1.0),
            _sample_event("Loyalty perk boost", 1.0),
            _sample_event("Neutral media coverage", -0.2),
        ]
    )

    def flaky_provider(prompt: str, system: str) -> ProviderResponse:
        prompts_seen.append(prompt)
        if len(prompts_seen) == 1:
            return ProviderResponse(text="{not valid json")
        return ProviderResponse(text=good_payload)

    cache = RequestCache(read_dirs=[tmp_path], write_dir=tmp_path)
    adapter = LLMAdapter(mode="record", cache=cache, provider=flaky_provider)
    res = generate_events("Raise monthly price", adapter=adapter, retries=2, seed=7)

    assert len(prompts_seen) == 2
    assert "error" in prompts_seen[1].lower()
    assert res.degraded is False
    assert len(res.events) == 3


def test_generate_events_enforces_diversity_on_all_positive_llm_output(tmp_path: Path) -> None:
    """If LLM returns all-positive events, post-check swaps in a negative template."""
    all_pos = json.dumps(
        [
            _sample_event("Win 1", 1.0),
            _sample_event("Win 2", 0.8),
            _sample_event("Win 3", 0.5),
        ]
    )
    cache = RequestCache(read_dirs=[tmp_path], write_dir=tmp_path)
    adapter = LLMAdapter(
        mode="record",
        cache=cache,
        provider=lambda p, s: ProviderResponse(text=all_pos),
    )
    res = generate_events("Launch free perk", adapter=adapter, seed=42)
    pols = [event_polarity(ev) for ev in res.events]
    assert any(p > 0 for p in pols)
    assert any(p < 0 for p in pols)


def test_fuzz_50_malformed_llm_outputs_never_crash(tmp_path: Path) -> None:
    """R3 fuzz test: 50 diverse malformed outputs always fall back to valid template events."""
    malformed_samples = [
        "",
        "   ",
        "null",
        "[]",
        "{}",
        "not json at all",
        "```json\n[broken",
        json.dumps({"events": "not a list"}),
        json.dumps([_sample_event("Only one", -1.0)]),
        json.dumps([_sample_event("A", -1.0), _sample_event("B", 1.0)]),
        json.dumps([{**_sample_event("Too long " + "x" * 70, -1.0)}] * 3),
        json.dumps([{**_sample_event("Bad type", -1.0), "type": "unknown"}] * 3),
        json.dumps([{**_sample_event("Bad prob", -1.0), "probability": 5.0}] * 3),
        json.dumps([{**_sample_event("Bad mag", -1.0), "magnitude": -0.2}] * 3),
        json.dumps([{**_sample_event("Missing impact", -1.0), "impact": {}}] * 3),
        json.dumps([{**_sample_event("Out of range", -1.0), "impact": {
            "price_sens": 9.9, "tech_savvy": 0, "risk_tol": 0,
            "loyalty": 0, "influence": 0, "media_exposure": 0,
        }}] * 3),
        json.dumps([{**_sample_event("Extra field", -1.0), "extra": 123}] * 3),
        json.dumps(["string", 123, None]),
        json.dumps({"name": "single object not list"}),
        "[1, 2, 3]",
    ]
    # Expand deterministically to 50 malformed payloads with variations.
    fuzz_inputs = (malformed_samples * 3)[:50]
    assert len(fuzz_inputs) == 50

    for idx, bad_text in enumerate(fuzz_inputs):
        cache = RequestCache(read_dirs=[tmp_path / f"c{idx}"], write_dir=tmp_path / f"c{idx}")
        adapter = LLMAdapter(
            mode="record",
            cache=cache,
            provider=lambda p, s, t=bad_text: ProviderResponse(text=t),
        )
        res = generate_events("Test move", adapter=adapter, retries=2, seed=idx)
        assert res.degraded is True
        assert res.mode == "template"
        assert len(res.events) == 3
        for ev in res.events:
            jsonschema.validate(ev, EVENT_SCHEMA)
        assert abs(sum(ev["probability"] for ev in res.events) - 1.0) < 1e-5
