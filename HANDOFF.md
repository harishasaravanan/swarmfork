# HANDOFF.md

## 1. Status
- **Phase:** P2 (Futures and Tree) — **Gate G2 PASSED**
- **Last gate passed:** G2 (`make run` builds full depth-3 tree with `LLM=off`, 47 tests green)
- **Last task done:** T2.5 (Event bus, bundle exporter, CLI `make run`, Gate G2 docs)
- **Date and time:** 2026-12-11T14:06Z

## 2. Next 3 tasks
1. **T3.1** — Implement FastAPI endpoints (`POST /api/run`, `GET /api/run/{id}`, `WS /ws/{id}`, `GET /api/node/{run}/{node}`, `POST /api/persona/voice`, `GET /api/bundles`) and event bus streaming (`swarmfork/orchestrator/api.py`).
2. **T3.2** — Build dashboard HTML/JS skeleton and offline bundle loader (`dashboard/index.html`, `dashboard/app.js`, vendored D3/Chart.js or zero-CDN local JS).
3. **T3.3** — Build interactive tree view (`dashboard/tree.js`) with emerald/amber/crimson node colors, metric labels, and indented-text fallback.

## 3. How to run
- **Setup:** `python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"`
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Run CLI (`LLM=off`):**
  ```bash
  make run
  ```
  Produces `results/bundles/tech_charge_rs_99_month_for_upi_transfers.json` (`339 KB`, `40` nodes, `mode=template`).

## 4. File map
- `data/event_templates.json` — 30 schema-valid events covering all 7 event types.
- `data/presets/{tech,campus,enterprise}.{yaml,personas.json}` — Crowd presets and committed backups.
- `swarmfork/crowd/{personas,graph,engine,metrics,layout}.py` — P1 crowd engine.
- `swarmfork/futures/{templates,tree,events}.py` — P2 template selector, BFS tree enumerator, and schema-safe event generator.
- `swarmfork/decision/metrics.py` — P2 plan metrics + deterministic `persona_reason()`.
- `swarmfork/orchestrator/{bus,bundle}.py` — JSONL event bus, run orchestrator, summary writer, and event-log rebuilder.
- `swarmfork/__main__.py` — CLI (`doctor`, `run`).
- `results/bundles/tech_charge_rs_99_month_for_upi_transfers.json` — Generated Gate G2 depth-3 bundle.
- `docs/learn/G{0,1,2}_*.md`, `docs/{PIPELINE,GLOSSARY,MATH,decisions,device_checks}.md` — Docs and learning guides.
- `tests/{unit,contract,e2e}/test_*.py` — 47 passing tests.

## 5. Decisions made
- Default `runs_dir` for ad-hoc CLI runs is `runs/tmp/` (gitignored), while `results/bundles/` stores exported bundles under `5 MB`.
- `rebuild_bundle_from_events()` recovers valid degraded bundles from truncated `events.jsonl` logs.

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`; `POST /api/autowin` wired in P3 and connected to real Auto-Win engine in P4.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.13, §8.1, §12.4). Check `make test`, then start Phase P3 with `T3.1` (`swarmfork/orchestrator/api.py`) and `T3.2`–`T3.6` (dashboard HTML/JS/D3/Canvas).
