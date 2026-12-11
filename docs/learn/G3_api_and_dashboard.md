# Gate G3: FastAPI Backend, WebSocket Stream, and Zero-CDN Dashboard

## 1. What we built
In Phase P3 (`T3.1`–`T3.6`), we built the FastAPI backend + WebSocket event streamer (`swarmfork/orchestrator/api.py`) and the zero-CDN, no-build HTML/JS dashboard (`dashboard/index.html`, `styles.css`, `app.js`, `tree.js`, `crowd.js`, plus locally vendored `dashboard/vendor/d3.v7.min.js`). The dashboard renders an interactive D3 scenario tree on the left and a 500-dot Canvas crowd map on the right, syncing both on branch click and showing trait bars, stance trajectories, and template reasons when clicking any dot.

## 2. Why it exists
A command-line JSON dump is hard to explore during a demo, and a React/Vite app can break on build tools or missing CDNs. By pairing FastAPI with a plain HTML/Canvas/vendored-D3 dashboard that loads `results/bundles/*.json` directly over `python -m http.server 8000` (or via a file picker), the entire interface still works even if the backend process is stopped.

## 3. How it works, step by step
1. **API & WebSocket (`api.py`):** `POST /api/run` executes `run_simulation()` and returns `{run_id}`; `GET /api/run/{id}` returns the schema-valid bundle; `WS /ws/{id}` streams every line from `events.jsonl`; `GET /api/node/{run}/{node}` returns one node's 500-float state; `POST /api/persona/voice` returns `persona_reason()` text; `GET /api/bundles` lists saved bundles under `results/bundles/`.
2. **Offline-first bundle loader (`app.js`):** On page load, `app.js` calls `GET /api/bundles`. If FastAPI is not running (e.g., under `make demo-static`), it falls back to `../results/bundles/tech_charge_rs_99_month_for_upi_transfers.json` or any local file chosen via `Load JSON`.
3. **Interactive tree (`tree.js`):** Renders nodes with vendored `d3.v7.min.js`, coloring disaster/negative nodes crimson, mixed nodes amber, and high-value nodes emerald, with `(approval% / churn% / polarization)` labels. If D3 is unavailable or toggled, `renderTextTree()` renders an indented text tree fallback.
4. **500-dot crowd map (`crowd.js`):** Plots each persona at its fixed PCA `xy` coordinate on `<canvas>`, tweening dot colors smoothly (`280 ms`) between green (approves), grey (neutral), and red (churns) whenever a branch is clicked, with gold rings on the top 5% influencers and a 200-dot fallback toggle.
5. **Metrics & Persona Card (`app.js`):** Displays `expected_value`, `worst_case`, `p_disaster`, worst-leaf objections, mode/degraded/assumption badges, and a per-dot persona inspector showing traits, stance trajectory from `n0`, and explanation text.

## 4. Worked example with real numbers
Verifying static serving (no backend) with Python's built-in HTTP server:

```text
/dashboard/index.html status= 200 bytes= 4921
/dashboard/vendor/d3.v7.min.js status= 200 bytes= 280622
/results/bundles/tech_charge_rs_99_month_for_upi_transfers.json status= 200 bytes= 346323
```

And running `make test`: `50 passed` (including `test_api_run_matches_cli_and_serves_nodes_voice_and_ws` and `test_fastapi_serves_dashboard_and_bundles`).

## 5. Code map
- `swarmfork/orchestrator/api.py` — FastAPI routes (`/api/run`, `/api/run/{id}`, `/ws/{id}`, `/api/node/...`, `/api/persona/voice`, `/api/autowin`, `/api/bundles`) and static mounts.
- `dashboard/index.html` — Split-screen UI shell, top controls, mode/assumption badges, and Explorer / Validation tabs.
- `dashboard/styles.css` — Dark-theme responsive layout and trait bar styles.
- `dashboard/tree.js` — Vendored D3 tree renderer + indented text tree fallback.
- `dashboard/crowd.js` — 500-dot Canvas renderer with color tweening, hit-testing, and 200-dot fallback.
- `dashboard/app.js` — State controller supporting FastAPI, `http.server` static bundles, and local `<input type="file">`.
- `dashboard/vendor/d3.v7.min.js` — Locally vendored D3 v7 (`275 KB`, zero CDN).
- `tests/e2e/test_api.py`, `tests/e2e/test_dashboard.py` — E2E API, WebSocket, zero-CDN, and bundle serving tests.

## 6. Try it yourself
1. Start the static offline dashboard server (no backend):
   ```bash
   make demo-static
   ```
   Open `http://localhost:8000/dashboard/` in your browser to explore the loaded bundle.
2. Or start the full FastAPI backend + dashboard:
   ```bash
   make serve
   ```
   Open `http://localhost:8000/` in your browser to run new moves interactively.
3. Run all 50 unit, contract, and E2E tests:
   ```bash
   make test
   ```
   Expected output: `50 passed`.

## 7. Common mistakes and how we avoided them
- **Tests overwriting committed bundles:** When `POST /api/run` in `test_api.py` ran `depth=2` without scoping `bundles_dir`, it overwrote `results/bundles/tech_...json`. Adding an explicit `bundles_dir` parameter on `run_simulation()` kept test runs isolated in `tmp_path`.
- **Root vs. `/dashboard/` relative asset paths:** Using root-relative `/dashboard/...` breaks when opened directly under `http.server` or `file://`. Redirecting `/` to `/dashboard/index.html` in FastAPI lets `dashboard/index.html` use clean relative paths (`styles.css`, `vendor/d3.v7.min.js`) everywhere.
- **External CDN failure offline:** Vendoring `d3.v7.min.js` in `dashboard/vendor/` and asserting zero `http://`/`https://` links in `test_dashboard.py` guarantees offline reliability.

## 8. Check yourself
1. How can the dashboard work with zero backend running?
2. What two fallback views exist in the dashboard UI?
3. Why does `api.py` redirect `/` to `/dashboard/index.html`?
4. What does clicking a tree node update on the right-hand panel?
5. What color ring identifies the top 5% influencer dots on the Canvas?

**Answers:**
1. It fetches a saved JSON bundle via `http.server` (`make demo-static`) or loads a local `.json` file via the `Load JSON` file picker.
2. Indented text tree fallback (`Text Tree Fallback` button or if `d3` fails) and `200-Dot Fallback` on the Canvas.
3. So relative asset paths (`styles.css`, `vendor/d3.v7.min.js`, `../results/bundles/...`) resolve identically under both FastAPI and `python -m http.server`.
4. It tweens all 500 persona dots to that node's stance colors and updates the node summary and selected Persona Card.
5. Gold (`#facc15`).
