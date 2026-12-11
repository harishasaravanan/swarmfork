# HANDOFF.md

## 1. Status
- **Phase:** P3 (API and Dashboard)
- **Last gate passed:** G2
- **Last task done:** T3.1 (`swarmfork/orchestrator/api.py` — FastAPI + WebSocket endpoints)
- **Date and time:** 2026-12-11T14:10Z

## 2. Next 3 tasks
1. **T3.2–T3.6** — Build zero-CDN plain HTML/JS dashboard (`dashboard/{index.html,styles.css,app.js,tree.js,crowd.js}` + `dashboard/vendor/d3.v7.min.js`), verify static bundle loading & FastAPI serving, write Gate G3 docs (`docs/learn/G3_api_and_dashboard.md`), tag `G3`, and push.
2. **T4.1** — Implement Auto-Win plan rewrite (`swarmfork/decision/autowin.py`) with `<= 0.5` clamp and 3 template mitigations, wired into `POST /api/autowin` and CLI.
3. **T4.2** — Pre-register backtest protocol (`results/backtest_protocol.md`), anonymized briefs (`data/cases/B{1,2,3}.json`), hand-authored launch impact vectors committed before scoring, tune on B1 only, tag `S-freeze`.

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`
- **Run CLI:** `make run`

## 4. File map
- `swarmfork/orchestrator/api.py` — FastAPI endpoints (`/api/run`, `/api/run/{id}`, `/ws/{id}`, `/api/node/{run}/{node}`, `/api/persona/voice`, `/api/autowin`, `/api/bundles`).
- `swarmfork/orchestrator/{bus,bundle}.py` — JSONL event bus, run orchestrator, and bundle exporter.
- `tests/e2e/test_api.py` — E2E API + WebSocket equivalence tests (48 passing tests total).

## 5. Decisions made
- `api.py` mounts `/results` and `/dashboard` + `/` so the same dashboard works both under `uvicorn` and `python -m http.server 8000` (`make demo-static`).

## 6. Known issues
- `browser` check `PENDING T3.2-T3.6`; `demo-replay` `PENDING P5`; `POST /api/autowin` returns `degraded: true` placeholder until `T4.1`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.13, §12.4). Check `make test`, then complete `T3.2`–`T3.6` (dashboard HTML/JS, tree, 500-dot Canvas, persona card, Gate G3 docs, tag `G3`).
