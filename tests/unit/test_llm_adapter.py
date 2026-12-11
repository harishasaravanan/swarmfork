"""Unit tests for LLM adapter, request-hash cache, budget meter, and degrade ladder."""

from __future__ import annotations

from pathlib import Path

from swarmfork.llm.adapter import LLMAdapter, LLMResult, ProviderResponse
from swarmfork.llm.cache import RequestCache
from swarmfork.llm.meter import BudgetMeter


def test_request_cache_deterministic_roundtrip(tmp_path: Path) -> None:
    """Cache keys must be deterministic and round-trip payloads cleanly."""
    cache = RequestCache(read_dirs=[tmp_path], write_dir=tmp_path)
    key1 = RequestCache.make_key(prompt="hello", system="sys", model="stub", schema_name="event")
    key2 = RequestCache.make_key(prompt="hello", system="sys", model="stub", schema_name="event")
    assert key1 == key2
    assert cache.get(key1) is None

    cache.set(key1, {"text": "world", "tokens_in": 5, "tokens_out": 2, "cost_usd": 0.001})
    hit = cache.get(key1)
    assert hit is not None
    assert hit["text"] == "world"


def test_budget_meter_enforces_max_usd() -> None:
    """Meter tracks tokens/USD and blocks calls once max_usd is reached."""
    meter = BudgetMeter(max_usd=0.01)
    assert meter.can_spend() is True
    meter.record(tokens_in=100, tokens_out=50, cost_usd=0.006)
    assert meter.calls == 1
    assert meter.can_spend() is True
    meter.record(tokens_in=100, tokens_out=50, cost_usd=0.004)
    assert meter.can_spend() is False


def test_adapter_off_mode_never_calls_provider(tmp_path: Path) -> None:
    """In off mode, adapter never calls provider and returns degraded template signal."""
    called = False

    def fake_provider(prompt: str, system: str) -> ProviderResponse:
        nonlocal called
        called = True
        return ProviderResponse(text="should not happen")

    adapter = LLMAdapter(
        mode="off",
        cache=RequestCache(read_dirs=[tmp_path], write_dir=tmp_path),
        provider=fake_provider,
    )
    res = adapter.complete("Generate 3 events", system="planner", schema_name="event")
    assert isinstance(res, LLMResult)
    assert called is False
    assert res.degraded is True
    assert res.mode == "template"
    assert res.reason == "llm_mode_off"


def test_adapter_record_then_replay_hits_cache(tmp_path: Path) -> None:
    """record mode writes cache using fake provider; replay mode reads it without provider."""
    calls = 0

    def fake_provider(prompt: str, system: str) -> ProviderResponse:
        nonlocal calls
        calls += 1
        return ProviderResponse(
            text='{"ok": true}',
            tokens_in=12,
            tokens_out=8,
            cost_usd=0.002,
        )

    cache = RequestCache(read_dirs=[tmp_path], write_dir=tmp_path)
    rec = LLMAdapter(mode="record", cache=cache, provider=fake_provider, model="fake-1")
    r1 = rec.complete("p1", system="s1", schema_name="event")
    assert calls == 1
    assert r1.mode == "live"
    assert r1.cached is False
    assert r1.degraded is False
    assert r1.text == '{"ok": true}'

    # Replay with no provider at all must hit the recorded cache entry.
    rep = LLMAdapter(mode="replay", cache=cache, provider=None, model="fake-1")
    r2 = rep.complete("p1", system="s1", schema_name="event")
    assert r2.mode == "replay"
    assert r2.cached is True
    assert r2.degraded is False
    assert r2.text == '{"ok": true}'


def test_adapter_degrades_on_budget_and_provider_error(tmp_path: Path) -> None:
    """Missing key, provider exception, or exhausted budget degrade cleanly without raising."""
    cache = RequestCache(read_dirs=[tmp_path], write_dir=tmp_path)

    # 1. live mode with no provider -> falls back to replay miss -> template
    no_prov = LLMAdapter(mode="live", cache=cache, provider=None)
    r1 = no_prov.complete("uncached")
    assert r1.degraded is True
    assert r1.mode == "template"
    assert "no_provider" in (r1.reason or "")

    # 2. live mode where provider raises -> falls back cleanly
    def failing_provider(prompt: str, system: str) -> ProviderResponse:
        raise RuntimeError("simulated timeout")

    err_adapter = LLMAdapter(mode="live", cache=cache, provider=failing_provider)
    r2 = err_adapter.complete("uncached-2")
    assert r2.degraded is True
    assert r2.mode == "template"
    assert "provider_error" in (r2.reason or "")

    # 3. live mode with exhausted budget -> skips provider, degrades
    called = False

    def ok_provider(prompt: str, system: str) -> ProviderResponse:
        nonlocal called
        called = True
        return ProviderResponse(text="ok", cost_usd=0.01)

    meter = BudgetMeter(max_usd=0.005)
    meter.record(tokens_in=10, tokens_out=10, cost_usd=0.005)
    budget_adapter = LLMAdapter(mode="live", cache=cache, meter=meter, provider=ok_provider)
    r3 = budget_adapter.complete("uncached-3")
    assert called is False
    assert r3.degraded is True
    assert r3.mode == "template"
    assert r3.reason == "budget_exhausted"
