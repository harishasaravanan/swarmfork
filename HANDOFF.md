# HANDOFF.md

## 1. Status
- **Phase:** P1 (Crowd Engine)
- **Last gate passed:** G0
- **Last task done:** T1.1 (`data/presets/{tech,campus,enterprise}.yaml`, `swarmfork/crowd/personas.py`, unit tests)
- **Date and time:** 2026-12-11T13:39Z

## 2. Next 3 tasks
1. **T1.2** — Implement Watts–Strogatz small-world social graph (`n=500, k=6, p=0.1`) and top-5% influencer flags (`swarmfork/crowd/graph.py`) with unit tests. Done when degree stats, edge weights, and influencer counts pass tests.
2. **T1.3** — Implement NumPy reaction + 2-step diffusion engine (`swarmfork/crowd/engine.py`) with unit and `< 50 ms` timing tests.
3. **T1.4** — Implement node metrics (`approval`, `churn`, `polarization`, `value_r`, `disaster`) and unit tests.

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/presets/{tech,campus,enterprise}.yaml` — Documented Beta-trait & segment presets.
- `swarmfork/crowd/personas.py` — Seeded 500-persona generator + template bios.
- `tests/unit/test_personas.py` — Unit tests for preset loading, reproducibility, and bounds.
- (Plus P0 files: `config.yaml`, `contracts/*.json`, `swarmfork/llm/*`, `docs/*`.)

## 5. Decisions made
- Preset YAML `trait_shifts` are documented modeling assumptions (`assumption: true`), clamped to `[0, 1]`. Unknown presets fall back to `tech` with `degraded=True`.

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`; `xy` PCA coordinates still `[0.0, 0.0]` until `T1.5`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.2, §7.3, §12.4). Check `make test`, then implement `T1.2` (`swarmfork/crowd/graph.py`) test-first via `tests/unit/test_graph.py`.
