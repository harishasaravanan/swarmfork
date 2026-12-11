# HANDOFF.md

## 1. Status
- **Phase:** P1 (Crowd Engine)
- **Last gate passed:** G0
- **Last task done:** T1.4 (`swarmfork/crowd/metrics.py` — node approval, churn, polarization, value_r, disaster)
- **Date and time:** 2026-12-11T13:45Z

## 2. Next 3 tasks
1. **T1.5** — Implement PCA 2D layout (`swarmfork/crowd/layout.py`), export `data/presets/{tech,campus,enterprise}.personas.json`, plot trait histograms, write Gate G1 docs (`docs/learn/G1_crowd_engine.md`), tag `G1`, and push.
2. **T2.1** — Create 30-event Template Library (`data/event_templates.json`) and keyword/diversity selector (`swarmfork/futures/templates.py`).
3. **T2.2** — Implement breadth-first tree enumerator (`swarmfork/futures/tree.py`) with depth 1/2/3 switch (`< 3 s` for 39 nodes with `LLM=off`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/presets/{tech,campus,enterprise}.yaml` — Documented Beta-trait & segment presets.
- `swarmfork/crowd/{personas,graph,engine,metrics}.py` — Persona generator, Watts–Strogatz graph, NumPy engine, and node metrics.
- `tests/unit/test_{personas,graph,engine,crowd_metrics,llm_adapter}.py`, `tests/contract/test_schemas.py` — 26 passing tests.

## 5. Decisions made
- `compute_node_metrics()` returns zeroed safe fallback dict on empty arrays (`degrade/never-raise` rule).

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`; `xy` PCA coordinates pending `T1.5`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.1, §12.4). Check `make test`, then implement `T1.5` (`swarmfork/crowd/layout.py`, preset backups, trait histograms, Gate G1 docs, tag `G1`).
