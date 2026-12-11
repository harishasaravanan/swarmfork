# HANDOFF.md

## 1. Status
- **Phase:** P4 (Auto-Win, Backtest, Sensitivity, Ablation) — **Gate G4 PASSED**
- **Last gate passed:** G4 (Auto-Win, `S-freeze` backtest, 100-run sensitivity, Ablation A1–A3, 60 tests green)
- **Last task done:** T4.5 (Ablation A1–A3 + Gate G4 docs)
- **Date and time:** 2026-12-11T16:21Z

## 2. Next 3 tasks
1. **T5.1** — Record golden run (`runs/golden/`), populate `cache/golden/` via stubbed deterministic `record` mode so `make demo-replay` runs offline with `mode=replay`.
2. **T5.2** — Generate and save 5 demo bundles under `results/bundles/` (`tech`, `campus`, `enterprise` + judge-style moves, with Auto-Win precomputed).
3. **T5.3–T5.4** — Implement `tests/e2e/test_output_guarantee.py` (degrade ladder rung-by-rung + output guarantee) and wire `make results`, then write `docs/learn/G5_replay_and_resilience.md`, tag `G5`, and push.

## 3. How to run
- **Setup:** `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Run CLI:** `make run` (add `--autowin` to include Auto-Win variant)
- **Validation:** `make backtest`, `make sensitivity`
- **Dashboard:** `make demo-static` (`http://localhost:8000/dashboard/`) or `make serve` (`http://localhost:8000/`)

## 4. File map
- `swarmfork/decision/autowin.py` — Clamped (`<= 0.5`) Auto-Win rewriter + 3 scripted templates.
- `swarmfork/validate/{backtest,sensitivity,ablation}.py` — Backtest, 100-run sensitivity sweep, and A1–A3 ablations.
- `results/{backtest,backtest_protocol,sensitivity}.{md,json}`, `results/ablation_{a1,a2_a3}.csv`, `results/figures/{trait_histograms,sensitivity,ablation_a1}.png` — Generated reports & plots.
- `data/cases/B{1,2,3}.json`, `data/baselines/B{1,2,3}.json` — Pre-registered case briefs & manual baseline files.
- `docs/learn/G{0,1,2,3,4}_*.md`, `docs/{PIPELINE,GLOSSARY,MATH,decisions,device_checks}.md` — Docs and learning guides.
- `tests/` — 60 passing tests.

## 5. Decisions made
- Frozen `S-freeze` parameters kept unchanged after `B2`/`B3` scoring (`2/3` directional consistency reported honestly).
- Tier-3 ablations `A2` (depth 1/2/3) and `A3` (100 vs 500 personas) also implemented in `ablation.py` alongside mandatory `A1`.

## 6. Known issues
- `B2` counter-case missed under `llm.mode: off` (`results/backtest.md`).
- `demo-replay` and `test_output_guarantee.py` pending `P5`.

## 7. Open questions for the human
- Human verification of `data/cases/*.json` primary sources (`"verified": false`) and optional single-shot LLM entries in `data/baselines/*.json`.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§4.3–§4.4, §12.4). Check `make test`, then execute Phase P5 (`T5.1` golden replay cache, `T5.2` 5 demo bundles, `T5.3` degrade ladder & `test_output_guarantee.py`, `T5.4` `make results`, Gate G5 docs, tag `G5`).
