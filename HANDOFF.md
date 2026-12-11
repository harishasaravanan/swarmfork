# HANDOFF.md

## 1. Status
- **Phase:** P2 (Futures and Tree)
- **Last gate passed:** G1
- **Last task done:** T2.3 (`swarmfork/futures/events.py` — schema-safe event generator, retry logic, 50-output fuzz test)
- **Date and time:** 2026-12-11T13:58Z

## 2. Next 3 tasks
1. **T2.4** — Implement Plan Metrics (`swarmfork/decision/metrics.py`: `expected_value`, `worst_case`, `worst_path`, `p_disaster`, `top_objections`) with hand-tree unit tests.
2. **T2.5** — Implement event log (`events.jsonl`), bundle exporter (`bundle.json`, `summary.md`), and CLI `make run` (`swarmfork/orchestrator/bundle.py`, `swarmfork/__main__.py`), plus Gate G2 docs, tag `G2`, and push.
3. **T3.1** — Implement FastAPI endpoints and event bus (`swarmfork/orchestrator/{api,bus}.py`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/event_templates.json` — 30 schema-valid events covering all 7 event types.
- `swarmfork/futures/{templates,tree,events}.py` — Template selector, BFS tree enumerator, and schema-safe event generator.
- `swarmfork/crowd/{personas,graph,engine,metrics,layout}.py` — Complete P1 crowd engine.
- `swarmfork/llm/{cache,meter,adapter}.py` — Request cache, USD meter, and degrade-ladder adapter.
- `tests/unit/test_*.py`, `tests/contract/test_schemas.py` — 41 passing tests.

## 5. Decisions made
- `generate_events()` uses Pydantic `EventSchema` (`extra="forbid"`) + 2 retries with validation error feedback, enforces positive/negative sibling diversity, and falls back cleanly to `select_template_events()`.

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.7, §7.12, §12.4). Check `make test`, then implement `T2.4` (`swarmfork/decision/metrics.py`) and `T2.5` (bundle exporter + CLI `make run`, Gate G2).
