# HANDOFF.md

## 1. Status
- **Phase:** P4 (Auto-Win, Backtest, Sensitivity, Ablation)
- **Last gate passed:** G3 (`S-freeze` active)
- **Last task done:** T4.3 (Backtest `B1`–`B3` scored once under `S-freeze`, `results/backtest.md`)
- **Date and time:** 2026-12-11T15:33Z

## 2. Next 3 tasks
1. **T4.4** — Implement 100-run sensitivity sweep (`swarmfork/validate/sensitivity.py`) + histogram plot (`results/figures/sensitivity.png`), wired to `make sensitivity`.
2. **T4.5** — Implement Ablation A1 table & summary plot (`swarmfork/validate/ablation.py`, `results/ablation_a1.csv`, `results/figures/ablation_a1.png`) + Gate G4 docs (`docs/learn/G4_autowin_and_validation.md`), tag `G4`, and push.
3. **T5.1–T5.2** — Golden run (`runs/golden/`), `record`/`replay` cache freeze, and 3 demo bundles (`results/bundles/`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Backtest:** `make backtest` -> `results/backtest.md` (scored once under `S-freeze`: `2 of 3`)

## 4. File map
- `results/backtest.md`, `results/backtest.json` — Frozen `S-freeze` backtest results (`2/3` full, `2/3` flat, `manual` not run).
- `results/backtest_protocol.md`, `data/cases/B{1,2,3}.json`, `data/baselines/B{1,2,3}.json` — Pre-registered protocol & briefs.
- `swarmfork/validate/backtest.py` — Backtest scoring harness.
- `swarmfork/decision/autowin.py` — Clamped Auto-Win rewriter.

## 5. Decisions made
- Kept `S-freeze` parameters untouched after scoring `B2` and `B3`. Reported `2 of 3` (`B2` missed as `-0.2440` vs known `positive`) with explicit limitation note.

## 6. Known issues
- `B2` counter-case missed under `llm.mode: off` generic templates (documented in `results/backtest.md`).

## 7. Open questions for the human
- Human verification of `data/cases/*.json` primary sources (`"verified": false`) and optional single-shot LLM entries in `data/baselines/*.json`.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.10–§7.11). Implement `T4.4` (100-run sensitivity sweep) and `T4.5` (ablation A1 + Gate G4 docs + tag `G4`).
