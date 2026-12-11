# HANDOFF.md

## 1. Status
- **Phase:** P4 (Auto-Win, Backtest, Sensitivity, Ablation)
- **Last gate passed:** G3 (`S-freeze` parameters frozen on B1 dev)
- **Last task done:** T4.2 (Pre-registered backtest protocol, B1 dev verification, tag `S-freeze`)
- **Date and time:** 2026-12-11T15:24Z

## 2. Next 3 tasks
1. **T4.3** — Score B1–B3 once via `make backtest` with frozen `S-freeze` config and write `results/backtest.md`.
2. **T4.4** — Implement 100-run sensitivity sweep (`swarmfork/validate/sensitivity.py`, `results/sensitivity.json`, `results/figures/sensitivity.png`).
3. **T4.5** — Implement Ablation A1 table & summary plot (`swarmfork/validate/ablation.py`, `results/ablation_a1.csv`, `results/figures/ablation_a1.png`) + Gate G4 docs (`docs/learn/G4_autowin_and_validation.md`), tag `G4`, and push.

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Backtest:** `make backtest` (runs once against `S-freeze` config)

## 4. File map
- `data/cases/B{1,2,3}.json`, `data/baselines/B{1,2,3}.json` — Pre-registered case briefs (`"verified": false`, `"authored_by": "coding agent"`) committed at `b9c69c0`.
- `results/backtest_protocol.md` — Pre-registered protocol with commit hash `b9c69c0f8846939d105bad9d2d992d264482f445`.
- `swarmfork/validate/backtest.py` — Backtest scoring harness (flat crowd vs full SwarmFork + manual baseline reader).
- `swarmfork/decision/autowin.py` — Clamped Auto-Win rewriter.

## 5. Decisions made
- Default parameters (`gamma=1.5, lambda=0.25, beta=1.3`) predicted `B1` (`negative`) cleanly (`median_delta_net_loyalty = -0.564`), so `config.yaml` is frozen unchanged at tag `S-freeze`.

## 6. Known issues
- `B2` and `B3` not yet scored (will be scored ONCE in `T4.3` immediately after `S-freeze`).

## 7. Open questions for the human
- Human verification of `data/cases/*.json` primary sources (`"verified": false`) and optional manual pasting of single-shot LLM answers in `data/baselines/*.json` remain open.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.9–§7.11). Run `make backtest` once (`T4.3`), then implement `T4.4` (sensitivity sweep) and `T4.5` (ablation A1 + Gate G4 docs + tag `G4`).
