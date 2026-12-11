# HANDOFF.md

## 1. Status
- **Phase:** P4 (Auto-Win, Backtest, Sensitivity, Ablation)
- **Last gate passed:** G3 (`S-freeze` active)
- **Last task done:** T4.4 (`swarmfork/validate/sensitivity.py`, 100-run sweep + `results/figures/sensitivity.png`)
- **Date and time:** 2026-12-11T16:17Z

## 2. Next 3 tasks
1. **T4.5** — Implement Ablation A1 (`swarmfork/validate/ablation.py`, `results/ablation_a1.csv`, `results/figures/ablation_a1.png`), write Gate G4 docs (`docs/learn/G4_autowin_and_validation.md`), tag `G4`, and push.
2. **T5.1** — Create golden run (`runs/golden/`), `record`/`replay` cache entries (`cache/golden/`), and verify `make demo-replay` works offline.
3. **T5.2–T5.4** — Save 5 demo bundles (`results/bundles/`), implement `make demo-static` + degrade-ladder tests (`test_output_guarantee.py`), wire `make results`, tag `G5`, and push.

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Backtest / Sensitivity:** `make backtest`, `make sensitivity`

## 4. File map
- `swarmfork/validate/{backtest,sensitivity}.py` — Pre-registered backtest and 100-run sensitivity sweep.
- `results/{backtest,backtest_protocol,sensitivity}.{md,json}`, `results/figures/sensitivity.png` — Validation outputs.
- `swarmfork/decision/autowin.py` — Clamped Auto-Win rewriter.

## 5. Decisions made
- `run_sensitivity()` holds the base event tree fixed across the 100 parameter/trait/seed perturbations so Kendall τ of leaf value rankings compares identical scenario paths.

## 6. Known issues
- `B2` counter-case missed under `llm.mode: off` (`results/backtest.md`).

## 7. Open questions for the human
- Human verification of `data/cases/*.json` primary sources (`"verified": false`) and optional single-shot LLM entries in `data/baselines/*.json`.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.11, §12.4). Complete `T4.5` (Ablation A1 + Gate G4 docs + tag `G4`), then move to Phase P5.
