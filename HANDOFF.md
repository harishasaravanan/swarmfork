# HANDOFF.md

## 1. Status
- **Phase:** P2 (Futures and Tree)
- **Last gate passed:** G1
- **Last task done:** T2.4 (`swarmfork/decision/metrics.py` — plan metrics & template persona reasons)
- **Date and time:** 2026-12-11T14:00Z

## 2. Next 3 tasks
1. **T2.5** — Implement event bus (`swarmfork/orchestrator/bus.py`), bundle exporter (`swarmfork/orchestrator/bundle.py`), and CLI `make run` (`swarmfork/__main__.py`), plus Gate G2 docs (`docs/learn/G2_futures_and_tree.md`), tag `G2`, and push.
2. **T3.1** — Implement FastAPI endpoints and WebSocket streaming (`swarmfork/orchestrator/api.py`).
3. **T3.2** — Build dashboard HTML/JS skeleton and offline bundle loader (`dashboard/index.html`, `dashboard/app.js`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/event_templates.json` — 30 schema-valid events covering all 7 event types.
- `swarmfork/futures/{templates,tree,events}.py` — Template selector, BFS tree enumerator, and schema-safe event generator.
- `swarmfork/decision/metrics.py` — Plan metrics (`expected_value`, `worst_case`, `worst_path`, `p_disaster`, `top_objections`) + `persona_reason()`.
- `swarmfork/crowd/{personas,graph,engine,metrics,layout}.py` — Complete P1 crowd engine.
- `swarmfork/llm/{cache,meter,adapter}.py` — Request cache, USD meter, and degrade-ladder adapter.
- `tests/unit/test_*.py`, `tests/contract/test_schemas.py` — 44 passing tests.

## 5. Decisions made
- `compute_plan_metrics()` identifies leaves dynamically (`id not in parent_ids`) so partial/truncated trees still compute valid plan metrics without crashing.

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§4.4, §7.12, §8.3, §12.4). Check `make test`, then finish `T2.5` (event bus, bundle exporter, CLI `make run`, Gate G2 docs, tag `G2`) and proceed to Phase P3.
