# Gate G0: Setup, Frozen Contracts, and the Offline LLM Adapter

## 1. What we built
In Phase P0 (`T0.1`–`T0.4`), we created the SwarmFork Python package layout, virtual environment (`.venv`), `Makefile`, and `doctor` health check. We froze the system configuration (`config.yaml`) and three JSON Schemas (`contracts/event.schema.json`, `contracts/autowin.schema.json`, `contracts/bundle.schema.json`) at git tag `S0`. We also built the LLM substrate (`swarmfork/llm/{cache,meter,adapter}.py`) with a deterministic SHA-256 request cache, a USD budget meter, and a non-raising degrade ladder that defaults to `llm.mode: "off"`.

## 2. Why it exists
Without strict contracts and an offline-safe LLM boundary, a multi-stage simulator can crash on malformed LLM JSON, silently exceed a budget, or break completely when no API key or internet connection exists. Freezing the schemas early (`S0`) ensures every downstream module (crowd engine, tree enumerator, dashboard, backtest) agrees on exact data shapes. The degrade ladder guarantees that SwarmFork always produces a valid output (`degraded: true` + `reason`) instead of throwing an unhandled exception.

## 3. How it works, step by step
1. **Environment check (`doctor`):** `scripts/doctor.py` verifies Python `>= 3.10`, checks all required packages via `pip check`, confirms port `8000` is free and disk space is `>= 2.0 GB`, and checks `config.yaml` and `contracts/*.json`.
2. **Contract enforcement (`contracts/*.json`):** Each event, Auto-Win plan rewrite, and exported run bundle has a formal JSON Schema (Draft 2020-12) validated by `jsonschema` in `tests/contract/test_schemas.py`. Notably, `autowin.schema.json` enforces `shock_dampening <= 0.5`.
3. **Request-hash caching (`cache.py`):** Before calling any provider, `RequestCache.make_key()` hashes `(prompt, system, model, schema_name)` with SHA-256 and checks `cache/golden/` and `cache/private/` for a matching `<hash>.json`.
4. **Budget guard (`meter.py`):** `BudgetMeter` counts `calls`, `tokens_in`, `tokens_out`, and `cost_usd`, returning `can_spend() == False` once `cost_usd >= max_usd`.
5. **Degrade ladder (`adapter.py`):** `LLMAdapter.complete()` checks `mode`: if `"off"`, it returns `LLMResult(text=None, mode="template", degraded=True, reason="llm_mode_off")`. In `"replay"` or `"live"`, it checks the cache first; if `"live"`/`"record"` lacks budget or a provider, or if the provider errors, it returns `degraded=True` with the reason rather than raising.

## 4. Worked example with real numbers
Running a small verification snippet against `contracts/event.schema.json` and `LLMAdapter`:

```text
schema_valid: True type: competitor magnitude: 0.6
off_mode: template degraded: True reason: llm_mode_off
record: live cached: False cost_usd: 0.0015
replay: replay cached: True degraded: False
```

Here, `ev` (`magnitude: 0.6`, 6 trait weights in `[-1, 1]`) passed `event.schema.json`; calling `LLMAdapter(mode='off')` returned `mode='template'`, `degraded=True`, `reason='llm_mode_off'`; recording a stub provider call spent `$0.0015` and wrote the SHA-256 JSON file; and `mode='replay'` read that exact cache hit back with `cached=True` and `degraded=False`.

## 5. Code map
- `Makefile` — Standard shortcuts (`make doctor`, `make lint`, `make test`, `make run`, etc.).
- `pyproject.toml` — Package metadata, runtime/dev dependencies, `ruff`, and `pytest` settings.
- `config.yaml` — Default simulation parameters and `llm.mode: "off"`.
- `contracts/event.schema.json` — Schema for branch events (6 traits, `probability`, `magnitude`, `type`).
- `contracts/autowin.schema.json` — Schema for plan rewrites (`shock_dampening <= 0.5`).
- `contracts/bundle.schema.json` — Schema for full run bundles (`mode`, `degraded`, `personas`, `nodes`, `plan_metrics`).
- `scripts/doctor.py` — Environment and readiness checks invoked by `python -m swarmfork doctor`.
- `swarmfork/__main__.py` — CLI entry point dispatching `doctor` (and upcoming `run`/`backtest`/`sensitivity`).
- `swarmfork/llm/cache.py` — Deterministic SHA-256 JSON request cache (`RequestCache`).
- `swarmfork/llm/meter.py` — Token and USD cost tracker (`BudgetMeter`).
- `swarmfork/llm/adapter.py` — Non-raising `LLMAdapter` implementing `off`/`replay`/`record`/`live` and the degrade ladder.
- `tests/contract/test_schemas.py` — Valid/invalid schema and `config.yaml` contract tests.
- `tests/unit/test_llm_adapter.py` — Unit tests for cache roundtrip, budget cap, and fallback modes.

## 6. Try it yourself
1. Run environment diagnostics:
   ```bash
   make doctor
   ```
   Expected output: six `[PASS]` lines for `python`, `packages`, `port_8000`, `disk`, `llm`, and `contracts`.
2. Run all contract and unit tests:
   ```bash
   make test
   ```
   Expected output: `9 passed` (`.venv/bin/pytest -q`).
3. Run the linter:
   ```bash
   make lint
   ```
   Expected output: `All checks passed!`.

## 7. Common mistakes and how we avoided them
- **Unquoted `off` in YAML 1.1:** `pyyaml` parses unquoted `mode: off` as Python `False`, not `"off"`. Our test-first check in `tests/contract/test_schemas.py` caught this immediately; we quoted `"off"` in `config.yaml` and also added `normalize_mode()` in `adapter.py` to coerce `False` safely to `"off"`.
- **Matplotlib config write error in read-only sandbox:** Importing `matplotlib` in `doctor.py` warned about `~/.config/matplotlib` being read-only; setting `os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")` inside `check_packages()` resolved it cleanly.
- **Forgetting to enforce clamps in contracts:** Putting `maximum: 0.5` on `shock_dampening` directly in `contracts/autowin.schema.json` ensures schema validation itself rejects uncapped mitigation proposals.

## 8. Check yourself
1. Why is `mode: "off"` quoted in `config.yaml`?
2. What is the maximum allowed value of `shock_dampening` in `contracts/autowin.schema.json`?
3. What happens if `LLMAdapter.complete()` is called in `live` mode with `provider=None`?
4. What four fields are hashed to form the `RequestCache` key?
5. Which git tag marks the frozen schemas and `config.yaml`?

**Answers:**
1. YAML 1.1 (`pyyaml`) parses unquoted `off` as boolean `False`; quoting preserves the string `"off"`.
2. `0.5` (50% maximum dampening, enforcing design decision D-08).
3. It checks the cache first and, on miss, degrades cleanly by returning `LLMResult(text=None, mode="template", degraded=True, reason="no_provider_configured")` without raising.
4. `prompt`, `system`, `model`, and `schema_name`.
5. `S0`.
