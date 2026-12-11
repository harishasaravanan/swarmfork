# HANDOFF.md

## 1. Status
- **Phase:** P5 (Cache, Presets, Replay, Bundles) — **Gate G5 PASSED (Features Frozen)**
- **Last gate passed:** G5 (`make demo-replay`, 5 curated bundles, `make results`, and `test_output_guarantee.py` all green; 63 tests passing)
- **Last task done:** T5.1–T5.4 (Golden replay cache, 5 Auto-Win bundles, degrade-ladder E2E tests, `make results`, Gate G5 docs)
- **Date and time:** 2026-12-11T16:26Z

## 2. Next 3 tasks
1. **T6.1** — Final polish pass: inspect all plots, dashboard, and code hygiene (`ruff`, `pytest`).
2. **T6.2** — Write `docs/video_script.md` (90 s and 3 min demo script per `MASTER_PROMPT.md` override, skipping actual video recording).
3. **T6.3** — Write comprehensive `README.md` (<15 min clean-clone quickstart), `docs/qa_sheet.md`, run two end-to-end rehearsals (`make doctor`, `make test`, `make demo-replay`, `make results`), write `docs/learn/G6_ship_and_polish.md`, update `HANDOFF.md`, tag `G6` + `v1.0-submit`, and push.

## 3. How to run
- **Setup:** `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Run CLI:** `make run` (or `make demo-replay` for offline `mode=replay`)
- **Regenerate all results:** `make results`
- **Static Dashboard:** `make demo-static` (`http://localhost:8000/dashboard/`)
- **FastAPI + Dashboard:** `make serve` (`http://localhost:8000/`)

## 4. File map
- `cache/golden/*.json`, `runs/golden/golden-upi-99/` — Offline replay cache and golden run.
- `results/bundles/*.json` — 5 curated Auto-Win bundles (`484–502 KB` each).
- `scripts/build_p5_assets.py` — Script that built `cache/golden/`, `runs/golden/`, and the 5 bundles.
- `tests/e2e/test_output_guarantee.py` — Degrade-ladder (Rungs 1–3) and fault-injection E2E tests.
- `docs/learn/G{0,1,2,3,4,5}_*.md` — Gate learning docs.

## 5. Decisions made
- Fixed `Makefile` `MOVE ?=` quoting so `make run` and `make demo-replay` handle multi-word moves cleanly.
- `make demo-replay` writes to `runs/tmp/demo_replay_bundle.json` with `--autowin` so it doesn't clobber the curated `results/bundles/`.

## 6. Known issues
- `B2` counter-case missed under `llm.mode: off` (`results/backtest.md`).

## 7. Open questions for the human
- Human verification of `data/cases/*.json` primary sources (`"verified": false`) and optional single-shot LLM entries in `data/baselines/*.json`.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§12.4, §12.6, §15). Execute Phase P6 (`T6.1` polish, `T6.2` `docs/video_script.md`, `T6.3` `README.md`, `docs/qa_sheet.md`, two rehearsals, `docs/learn/G6_ship_and_polish.md`), tag `G6` and `v1.0-submit`, and push.
