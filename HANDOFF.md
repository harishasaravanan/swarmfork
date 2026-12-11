# HANDOFF.md

## 1. Status
- **Phase:** P3 (API and Dashboard) — **Gate G3 PASSED**
- **Last gate passed:** G3 (FastAPI + WebSocket + zero-CDN offline dashboard verified, 50 tests green)
- **Last task done:** T3.2–T3.6 (Zero-CDN dashboard, D3 tree + text fallback, 500-dot Canvas + 200-dot fallback, persona card, metrics panel, Gate G3 docs)
- **Date and time:** 2026-12-11T14:16Z

## 2. Next 3 tasks
1. **T4.1** — Implement Auto-Win (`swarmfork/decision/autowin.py`) with 3 hand-written mitigation templates (`grandfathering`, `student_exemption`, `proactive_messaging`), strict `<= 0.5` dampening clamp, re-simulation over the exact same `fixed_children` futures, and wire into `POST /api/autowin`.
2. **T4.2** — Pre-register backtest protocol (`results/backtest_protocol.md`), write anonymized briefs (`data/cases/B{1,2,3}.json`, `"verified": false`), hand-author launch impact vectors & commit BEFORE any scoring code runs, tune parameters on B1 only, and tag `S-freeze`.
3. **T4.3** — Score B2 and B3 once with frozen config + baselines (single-shot manual placeholder `data/baselines/*.json`, flat crowd depth-1 no-diffusion, full SwarmFork) and write `results/backtest.md`.

## 3. How to run
- **Setup:** `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Run CLI (`LLM=off`):** `make run`
- **Static Dashboard (no backend):** `make demo-static` -> open `http://localhost:8000/dashboard/`
- **FastAPI + Dashboard:** `make serve` -> open `http://localhost:8000/`

## 4. File map
- `dashboard/{index.html,styles.css,app.js,tree.js,crowd.js}` & `dashboard/vendor/d3.v7.min.js` — Zero-CDN offline + live dashboard.
- `swarmfork/orchestrator/{api,bus,bundle}.py` — FastAPI + WebSocket API, JSONL event bus, run orchestrator, and bundle exporter.
- `swarmfork/decision/metrics.py` — Plan metrics + `persona_reason()`.
- `swarmfork/futures/{templates,tree,events}.py` — Template library, BFS tree enumerator, and schema-safe event generator.
- `swarmfork/crowd/{personas,graph,engine,metrics,layout}.py` — Crowd generator, graph, NumPy engine, metrics, and PCA layout.
- `swarmfork/llm/{cache,meter,adapter}.py` — Request cache, USD meter, and degrade-ladder adapter.
- `docs/learn/G{0,1,2,3}_*.md`, `docs/{PIPELINE,GLOSSARY,MATH,decisions,device_checks}.md` — Docs and learning guides.
- `tests/{unit,contract,e2e}/test_*.py` — 50 passing tests.

## 5. Decisions made
- Vendored `d3.v7.min.js` locally (`275 KB`) and used relative asset paths in `dashboard/index.html` + FastAPI `/` redirect to `/dashboard/index.html` so both `make demo-static` and `make serve` work identically offline.
- Added `bundles_dir` parameter to `run_simulation()` so API tests do not overwrite committed `results/bundles/`.

## 6. Known issues
- `demo-replay` `PENDING P5`; `POST /api/autowin` returns placeholder until `T4.1`.
- Backtest & Sensitivity tab in dashboard shows placeholder until `P4` generates `results/backtest.md` and `results/sensitivity.json`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.8–§7.11, §12.4) + `docs/MASTER_PROMPT.md` backtest rules. Check `make test`, then start Phase P4 with `T4.1` (Auto-Win with clamp + 3 template mitigations) and `T4.2` (pre-registered backtest protocol & B1 tuning -> tag `S-freeze`).
