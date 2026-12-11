# HANDOFF.md

## 1. Status
- **Phase:** P1 (Crowd Engine)
- **Last gate passed:** G0
- **Last task done:** T1.3 (`swarmfork/crowd/engine.py` — NumPy reaction + 2-step diffusion engine)
- **Date and time:** 2026-12-11T13:43Z

## 2. Next 3 tasks
1. **T1.4** — Implement node metrics (`approval`, `churn`, `polarization`, `value_r`, `disaster`) in `swarmfork/crowd/metrics.py` with unit tests.
2. **T1.5** — Implement PCA 2D layout (`xy`), preset JSON backups (`data/presets/*.personas.json`), trait histogram plots, and Gate G1 learning docs (`docs/learn/G1_crowd_engine.md`), then tag `G1` and push.
3. **T2.1** — Create 30-event Template Library (`data/event_templates.json`) and keyword/diversity selector (`swarmfork/futures/templates.py`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/presets/{tech,campus,enterprise}.yaml` — Documented Beta-trait & segment presets.
- `swarmfork/crowd/personas.py` — Seeded 500-persona generator + template bios.
- `swarmfork/crowd/graph.py` — Watts–Strogatz small-world graph + influencer flags.
- `swarmfork/crowd/engine.py` — Pure NumPy reaction, loyalty inertia, 2-step diffusion (`beta=1.3`), and clamped `shock_dampening`.
- `tests/unit/test_{personas,graph,engine,llm_adapter}.py`, `tests/contract/test_schemas.py` — 23 passing tests.

## 5. Decisions made
- `shock_dampening` scales negative `delta` values by `(1 - min(0.5, mitigation_clamp, shock_dampening))` while leaving positive reactions intact (enforcing D-08).

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`; `xy` PCA coordinates still `[0.0, 0.0]` until `T1.5`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.1, §7.3, §12.4). Check `make test`, then implement `T1.4` (`swarmfork/crowd/metrics.py`) and `T1.5` (PCA layout, backups, Gate G1 docs).
