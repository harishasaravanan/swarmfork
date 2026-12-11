# HANDOFF.md

## 1. Status
- **Phase:** P4 (Auto-Win, Backtest, Sensitivity, Ablation)
- **Last gate passed:** G3
- **Last task done:** T4.1 (`swarmfork/decision/autowin.py` — clamped Auto-Win + 3 template mitigations)
- **Date and time:** 2026-12-11T15:14Z

## 2. Next 3 tasks
1. **T4.2** — Commit anonymized case briefs + hand-authored launch vectors (`data/cases/B{1,2,3}.json`) BEFORE writing scoring code, record commit hash in `results/backtest_protocol.md`, tune on B1 only, tag `S-freeze`.
2. **T4.3** — Score B2 & B3 once with frozen `S-freeze` config + baselines (`data/baselines/*.json`), write `results/backtest.md`.
3. **T4.4** — Run 100-run sensitivity sweep (`swarmfork/validate/sensitivity.py`) + stability plot (`results/figures/sensitivity.png`, `results/sensitivity.json`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Run CLI with Auto-Win:** `.venv/bin/python -m swarmfork run --move "..." --preset tech --autowin`
- **Static Dashboard:** `make demo-static` (`http://localhost:8000/dashboard/`)
- **FastAPI + Dashboard:** `make serve` (`http://localhost:8000/`)

## 4. File map
- `swarmfork/decision/autowin.py` — Clamped (`<= 0.5`) Auto-Win mitigation rewriter with 3 scripted templates + same-futures replay.
- `dashboard/*`, `swarmfork/orchestrator/*`, `swarmfork/futures/*`, `swarmfork/crowd/*`, `swarmfork/llm/*` — Complete P0–P3 implementation.
- `tests/` — 54 passing tests.

## 5. Decisions made
- `apply_autowin()` extracts `fixed_children` from the original bundle nodes and re-runs `build_tree()` with `shock_dampening <= 0.5` so variant comparison holds the world events constant (SAD §7.8).

## 6. Known issues
- `demo-replay` `PENDING P5`; Backtest & Sensitivity reports `PENDING T4.2-T4.4`.

## 7. Open questions for the human
- Case briefs in `data/cases/*.json` will start with `"verified": false`; human verification from primary sources is pending (`AGENTS.md` §4).

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.9–§7.11) + `docs/MASTER_PROMPT.md`. Check `make test`, then complete `T4.2`–`T4.5` (pre-registered backtest, `S-freeze`, sensitivity sweep, ablation A1, Gate G4).
