# HANDOFF.md

## 1. Status
- **Phase:** P6 (Polish, Docs, Rehearsal, Final Tag) — **COMPLETE (Gate G6 PASSED, tag `v1.0-submit`)**
- **Last gate passed:** G6 (All gates G0–G6 passed; 63 tests green; two full rehearsals passed)
- **Last task done:** T6.1–T6.3 (Influencer ripple rings, `docs/video_script.md`, `docs/qa_sheet.md`, `README.md`, `docs/learn/G6_ship_and_polish.md`, rehearsals, `v1.0-submit`)
- **Date and time:** 2026-12-11T16:45Z

## 2. Next 3 tasks
1. **Human visual browser check** — Run `make demo-static` (or `make serve`) and inspect `http://localhost:8000/dashboard/` in a Windows browser (`docs/device_checks.md`).
2. **Human case verification (SAD §13.4 O7)** — Verify `data/cases/B{1,2,3}.json` facts from primary filings/news and flip `"verified": false` to `true` once checked.
3. **Optional manual single-shot LLM baseline** — Paste free-chat LLM predictions into `data/baselines/B{1,2,3}.json` (`"answer"`, `"predicted_direction"`) and re-run `make backtest` + `make results` if desired.

## 3. How to run
- **Setup:** `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Run CLI (`LLM=off`):** `make run`
- **Offline Replay:** `make demo-replay`
- **Regenerate all figures & tables:** `make results`
- **Static Dashboard (no backend):** `make demo-static` -> `http://localhost:8000/dashboard/`
- **FastAPI + Dashboard:** `make serve` -> `http://localhost:8000/`

## 4. File map
- `README.md`, `Makefile`, `config.yaml`, `pyproject.toml`, `.env.example`, `.gitignore`
- `contracts/{event,autowin,bundle}.schema.json` — Frozen contracts (`S0`).
- `data/event_templates.json`, `data/presets/*`, `data/cases/B{1,2,3}.json`, `data/baselines/B{1,2,3}.json`
- `swarmfork/llm/{cache,meter,adapter}.py` — SHA-256 request cache, USD meter, degrade-ladder adapter.
- `swarmfork/crowd/{personas,graph,engine,metrics,layout}.py` — 500-persona generator, Watts–Strogatz graph, NumPy engine, metrics, PCA layout.
- `swarmfork/futures/{templates,events,tree}.py` — 30-event library, schema-safe generator + retries, BFS tree enumerator.
- `swarmfork/decision/{metrics,autowin}.py` — Plan metrics, template reasons, clamped Auto-Win (`<= 0.5`).
- `swarmfork/validate/{backtest,sensitivity,ablation}.py` — Pre-registered backtest (`S-freeze`), 100-run sensitivity sweep, A1–A3 ablations.
- `swarmfork/orchestrator/{bus,bundle,api}.py` — `events.jsonl` bus, bundle exporter/rebuilder, FastAPI + WebSocket server.
- `dashboard/{index.html,styles.css,app.js,tree.js,crowd.js}` & `dashboard/vendor/d3.v7.min.js`
- `cache/golden/*.json`, `runs/golden/golden-upi-99/` — Offline replay cache and golden run.
- `results/{backtest_protocol,backtest,sensitivity}.{md,json}`, `results/ablation_{a1,a2_a3}.csv`, `results/bundles/*.json`, `results/figures/*.png`
- `docs/{PIPELINE,GLOSSARY,MATH,decisions,device_checks,qa_sheet,video_script}.md`, `docs/learn/G{0..6}_*.md`
- `tests/{contract,unit,e2e}/*.py` — 63 passing tests.

## 5. Decisions made
- Followed `AGENTS.md` and `docs/MASTER_PROMPT.md` overrides: Python 3.14.4 (`>= 3.10`), `llm.mode: "off"`, stub/cache-only LLM (`T2.3` fuzz-tested), and `docs/video_script.md` replacing recorded video (`T6.2`).
- Parameters frozen at `S-freeze` without post-hoc tuning (`backtest` = `2/3` reported honestly).

## 6. Known issues
- `B2` counter-case missed (`-0.2440` vs known `positive`) under `llm.mode: "off"` generic templates (`results/backtest.md`).
- `data/cases/*.json` remain `"verified": false` and `data/baselines/*.json` remain `"not run"` until human review.

## 7. Open questions for the human
1. Have you verified the historical figures/sources for `B1`–`B3` in `data/cases/*.json`?
2. Would you like to paste single-shot LLM responses into `data/baselines/B{1,2,3}.json`?
3. Does the Windows browser rendering at `http://localhost:8000/dashboard/` look sharp at your target resolution?

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `README.md`. All phases P0–P6 are complete at tag `v1.0-submit`. Run `make doctor && make test && make demo-replay` to verify the workspace, then assist the human with any optional case-fact verification (`data/cases/*.json`), manual baseline entries (`data/baselines/*.json`), or dashboard tweaks.
