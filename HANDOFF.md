# HANDOFF.md

## 1. Status
- **Phase:** P2 (Futures and Tree)
- **Last gate passed:** G1
- **Last task done:** T2.1 (`data/event_templates.json`, `swarmfork/futures/templates.py`)
- **Date and time:** 2026-12-11T13:54Z

## 2. Next 3 tasks
1. **T2.2** — Implement breadth-first Tree Enumerator (`swarmfork/futures/tree.py`) with depth 1/2/3 switch (`< 3 s` for depth 3 with `LLM=off`).
2. **T2.3** — Implement schema-validated LLM event generator (`swarmfork/futures/events.py`) with 2 retries, template fallback, and 50-output fuzz test (LLM stubbed per `MASTER_PROMPT.md`).
3. **T2.4** — Implement Plan Metrics (`swarmfork/decision/metrics.py`: `expected_value`, `worst_case`, `worst_path`, `p_disaster`, `top_objections`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/event_templates.json` — 30 schema-valid events covering all 7 event types.
- `swarmfork/futures/templates.py` — Template loader, keyword + diversity selector, and launch move scorer.
- `swarmfork/crowd/{personas,graph,engine,metrics,layout}.py` — Complete P1 crowd engine.
- `swarmfork/llm/{cache,meter,adapter}.py` — Request cache, USD meter, and degrade-ladder adapter.
- `tests/unit/test_*.py`, `tests/contract/test_schemas.py` — 32 passing tests.

## 5. Decisions made
- `event_templates.json` keeps strictly the 6 schema fields (`additionalProperties: false` in `event.schema.json`); matching scores overlap on `name + type + description`.
- Depth 3 tree structure: 1 root launch node (`depth=0`) + 39 enumerated child event nodes (`3 + 9 + 27 = 39`, `27` leaves) = 40 total node entries.

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.4–§7.7, §12.4). Check `make test`, then continue P2 with `T2.2` (`swarmfork/futures/tree.py`), `T2.3`, `T2.4`, and `T2.5`.
