# SwarmFork

> **"Don't guess one future. Simulate 500 people across every future, check the simulator against history, then fix the plan."**

SwarmFork is a crowd-simulated multiverse planner that stress-tests a proposed product, pricing, or policy move across an exhaustive 3-level scenario tree (40 nodes total: 1 root launch + 39 future branches, 27 leaves), backtests itself on anonymized historical cases with frozen parameters, and generates a clamped **Auto-Win** mitigation variant over the same futures.

Built to run **100% offline on one laptop** (Python 3.10+, NumPy, NetworkX, FastAPI, plain HTML/Canvas + locally vendored D3, default `llm.mode: "off"`).

---

## Quickstart (< 15 Minutes from Clean Clone)

```bash
# 1. Create virtual environment and install dependencies
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"

# 2. Verify environment, packages, port 8000, disk, contracts
make doctor

# 3. Run unit, contract, fuzz, and E2E tests (63 tests) + linter
make test
make lint

# 4. Run a full depth-3 tree from the CLI (LLM=off -> mode=template)
make run

# 5. Open the offline dashboard with no backend (static bundle mode)
make demo-static
# Open http://localhost:8000/dashboard/ in your browser

# Or start the FastAPI backend + WebSocket + dashboard
make serve
# Open http://localhost:8000/ in your browser
```

---

## Key Commands

| Command | Purpose |
| --- | --- |
| `make doctor` | Check Python `>= 3.10`, `pip check`, port `8000`, disk space, `config.yaml`, and contracts |
| `make test` | Run all 63 unit, contract, 50-output fuzz, and E2E tests (`pytest -q`) |
| `make lint` | Run `ruff check .` |
| `make run MOVE="..." PRESET=tech` | Run a depth-3 scenario tree (`mode=template`, writes `events.jsonl`, `bundle.json`, `summary.md`) |
| `make demo-replay` | Run offline golden replay against `cache/golden/` (`mode=replay`, `--autowin`) |
| `make demo-static` | Serve the zero-CDN dashboard + 5 curated bundles via `python -m http.server 8000` |
| `make serve` | Run FastAPI + WebSocket server + dashboard on `http://localhost:8000` |
| `make backtest` | Run pre-registered backtest (`B1`–`B3`) under frozen `S-freeze` config |
| `make sensitivity` | Run 100-iteration parameter/trait/seed sensitivity sweep + histogram plot |
| `make results` | Regenerate preset backups, trait histograms, backtest, sensitivity, and A1–A3 ablations |

---

## Measured Results (Offline Build, `mode: template` / `scripted` / `replay`)

- **Engine Speed:** `0.673 ms` per 500-persona node (target `< 50 ms`); full 40-node depth-3 tree builds in `< 1 s` (target `< 3 s`).
- **Auto-Win (`mode: scripted`, `shock_dampening = 0.30` <= `0.50` clamp)** on `"Charge Rs 99/month for UPI transfers over Rs 5000"` (`tech`, depth 3):
  - `expected_value`: `+0.3144` -> `+0.7264` (`+0.4120`)
  - `worst_case`: `-0.4810` -> `+0.2200` (`+0.7010`)
  - `p_disaster`: `0.1195` -> `0.0000` (`-0.1195`)
- **Pre-Registered Backtest (`S-freeze`, commit `b9c69c0`):**
  - Directional consistency: **2 of 3** (`B1` dev `negative` matched `-0.5640`; `B3` test `negative` matched `-0.7140`; `B2` counter-case predicted `-0.2440` vs known `positive`).
  - Single-shot LLM baseline (`data/baselines/*.json`): `not run (manual)` (no API key / free-chat entries awaiting human input).
  - *Disclosure:* `n = 3` supports directional consistency only; case facts carry `"verified": false` pending primary-source verification; residual contamination from coding-agent launch vectors is disclosed in [results/backtest.md](results/backtest.md).
- **Sensitivity Sweep (`N = 100`, `mode: template`):**
  - Direction stability: **100.0%**
  - Top-ranked plan stability (Original vs Auto-Win): **100.0%**
  - Mean leaf-ordering Kendall `tau`: **0.9255**

---

## Scope & Deliverables Checklist (SAD §2 & §15)

| Requirement | Tier | Status | Notes |
| --- | --- | --- | --- |
| Persona generator (`500`, 3 presets, backups, histograms) | 1 | Achieved | `swarmfork/crowd/personas.py`, `data/presets/*.personas.json` |
| Reaction + 2-step Watts–Strogatz diffusion (`< 50 ms`) | 1 | Achieved | `swarmfork/crowd/{graph,engine,metrics}.py` (`0.673 ms`/node) |
| 30-event Template Library & schema-safe fuzz-tested generator | 1 | Achieved (LLM stubbed) | `data/event_templates.json`, 50-output fuzz test; live API calls disabled per `AGENTS.md` |
| Exhaustive tree enumerator + plan metrics + CLI (`make run`) | 1 | Achieved | `swarmfork/futures/tree.py`, `swarmfork/decision/metrics.py` |
| FastAPI + WebSocket + zero-CDN D3/Canvas dashboard | 1 | Achieved | `swarmfork/orchestrator/api.py`, `dashboard/` |
| Degrade ladder + output guarantee (`events.jsonl`, `bundle.json`, `summary.md`) | 1 | Achieved | `tests/e2e/test_output_guarantee.py` |
| Clamped Auto-Win (`<= 0.5`), Backtest `B1`–`B3`, Sensitivity (`100` runs), Ablation A1 | 2 | Achieved | `single_shot_llm` baseline left `manual` (`not run`) without an API key |
| Offline replay (`make demo-replay`) + 5 curated bundles | 2 | Achieved | `cache/golden/`, `runs/golden/`, `results/bundles/*.json` |
| Influencer ripple rings + A2/A3 ablations | 3 | Achieved | `dashboard/crowd.js`, `results/ablation_a2_a3.csv` |
| Live LLM calls & screen-recorded video | — | Skipped by rule | `llm.mode: off` (`AGENTS.md` §2); script in [docs/video_script.md](docs/video_script.md) (`MASTER_PROMPT.md`) |

---

## Documentation & Learning Guides

- Architecture & contracts: [docs/SAD.md](docs/SAD.md), [docs/PIPELINE.md](docs/PIPELINE.md), [docs/GLOSSARY.md](docs/GLOSSARY.md), [docs/MATH.md](docs/MATH.md), [docs/decisions.md](docs/decisions.md)
- Gate-by-gate learning guides:
  - [G0: Setup & Frozen Contracts](docs/learn/G0_setup_and_contracts.md)
  - [G1: Synthetic Crowd & Vector Engine](docs/learn/G1_crowd_engine.md)
  - [G2: Event Templates, Scenario Tree & Bundles](docs/learn/G2_futures_and_tree.md)
  - [G3: FastAPI & Zero-CDN Dashboard](docs/learn/G3_api_and_dashboard.md)
  - [G4: Clamped Auto-Win, Backtest, Sensitivity & Ablations](docs/learn/G4_autowin_and_validation.md)
  - [G5: Golden Replay, Bundles & Degrade Ladder](docs/learn/G5_replay_and_resilience.md)
  - [G6: Ship, Polish & Rehearsal](docs/learn/G6_ship_and_polish.md)
- Demo script & Q&A: [docs/video_script.md](docs/video_script.md), [docs/qa_sheet.md](docs/qa_sheet.md)
- Project handoff & resume state: [HANDOFF.md](HANDOFF.md)
