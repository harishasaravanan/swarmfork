# HANDOFF.md

## 1. Status
- **Phase:** P2 (Futures and Tree)
- **Last gate passed:** G1
- **Last task done:** T2.2 (`swarmfork/futures/tree.py` — breadth-first tree enumerator)
- **Date and time:** 2026-12-11T13:56Z

## 2. Next 3 tasks
1. **T2.3** — Implement schema-safe event generator (`swarmfork/futures/events.py`) with Pydantic validation, 2 retries, diversity check, template fallback, and 50-output fuzz test (LLM stubbed).
2. **T2.4** — Implement Plan Metrics (`swarmfork/decision/metrics.py`: `expected_value`, `worst_case`, `worst_path`, `p_disaster`, `top_objections`).
3. **T2.5** — Implement event log, bundle exporter, and CLI `make run` (`swarmfork/orchestrator/bundle.py`, `swarmfork/__main__.py`), plus Gate G2 learning docs (`docs/learn/G2_futures_and_tree.md`), tag `G2`, and push.

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/event_templates.json` — 30 schema-valid events covering all 7 event types.
- `swarmfork/futures/{templates,tree}.py` — Template selector and BFS scenario tree enumerator (`depth=1..3`).
- `swarmfork/crowd/{personas,graph,engine,metrics,layout}.py` — Complete P1 crowd engine.
- `swarmfork/llm/{cache,meter,adapter}.py` — Request cache, USD meter, and degrade-ladder adapter.
- `tests/unit/test_*.py`, `tests/contract/test_schemas.py` — 37 passing tests.

## 5. Decisions made
- `build_tree()` accepts optional `fixed_children` and `shock_dampening` so Auto-Win (`P4`) can replay exact world futures over a modified plan without code duplication.

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.4, §7.7, §7.12, §12.4). Check `make test`, then implement `T2.3` (`swarmfork/futures/events.py`), `T2.4`, and `T2.5`.
