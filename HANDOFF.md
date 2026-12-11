# HANDOFF.md

## 1. Status
- **Phase:** P1 (Crowd Engine)
- **Last gate passed:** G0
- **Last task done:** T1.2 (`swarmfork/crowd/graph.py` — Watts–Strogatz graph + top-5% influencers)
- **Date and time:** 2026-12-11T13:41Z

## 2. Next 3 tasks
1. **T1.3** — Implement NumPy reaction + 2-step diffusion engine (`swarmfork/crowd/engine.py`) with unit and `< 50 ms` timing tests. Done when monotonicity, `[-1, 1]` bounds, determinism, and speed tests pass.
2. **T1.4** — Implement node metrics (`approval`, `churn`, `polarization`, `value_r`, `disaster`) and unit tests (`swarmfork/crowd/metrics.py`).
3. **T1.5** — Implement PCA 2D layout (`xy`), preset JSON backup export, trait histogram plotting, and Gate G1 docs (`docs/learn/G1_crowd_engine.md`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/presets/{tech,campus,enterprise}.yaml` — Documented Beta-trait & segment presets.
- `swarmfork/crowd/personas.py` — Seeded 500-persona generator + template bios.
- `swarmfork/crowd/graph.py` — Watts–Strogatz small-world graph (`n=500, k=6, p=0.1`) + influencer flags.
- `tests/unit/test_{personas,graph,llm_adapter}.py`, `tests/contract/test_schemas.py` — Passing test suite (18 tests).

## 5. Decisions made
- `SocialGraph` stores symmetric `(n, n)` binary `adj` and `weights = max(0.05, influence)` so diffusion stays vectorized (`< 1 ms`) with zero divide-by-zero edge cases. Includes ring-lattice fallback if NetworkX fails.

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`; `xy` PCA coordinates still `[0.0, 0.0]` until `T1.5`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.3, §12.4). Check `make test`, then implement `T1.3` (`swarmfork/crowd/engine.py`) test-first via `tests/unit/test_engine.py`.
