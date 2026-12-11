# Architecture and Implementation Decisions

## Design Decisions (from `docs/SAD.md`)
- **D-01**: Exhaustive tree enumeration (3 levels × 3 events = 39 nodes), not MCTS.
- **D-02**: Tree branches represent world events; plan variants (original vs Auto-Win) are compared across the same futures.
- **D-03**: Hybrid engine: NumPy for 500-persona reaction and diffusion; LLM (or template library) for event proposals, impact scoring, persona voice, and plan rewrite.
- **D-04**: 30-event Template Library with preset impact vectors replaces the LLM cleanly when `llm.mode: off`.
- **D-05**: Backtest on 3 anonymized historical cases with parameters frozen at `S-freeze` before scoring B2 and B3.
- **D-06**: Sensitivity sweep reports ranking and direction stability under ±20% weight perturbation and seed variation.
- **D-07**: Case briefs are anonymized; residual contamination is explicitly disclosed.
- **D-08**: Auto-Win mitigation effects are clamped (`shock_dampening <= 0.5`).
- **D-09**: `events.jsonl` is the single source of truth for replay, benchmarks, and dashboard rebuilding.
- **D-10**: Every run exports a static `bundle.json` readable by the dashboard with no backend.
- **D-11**: Every printed or plotted metric carries a mode label (`live`, `replay`, `template`, `scripted`, `manual`).
- **D-12**: Plain HTML/JS + Canvas + locally vendored D3 (no React, no MCTS, no UMAP, no build step).
- **D-13**: Output guarantee — no stage raises or returns empty; failures return a valid fallback with `degraded: true` and a reason.

## P0 Environment & Contract Decisions (`S0`)
- **Python 3.10+ (`AGENTS.md` §2)**: Host runs Python 3.14.4; all dependencies in `pyproject.toml` installed cleanly in `.venv`.
- **Offline LLM Default (`AGENTS.md` §2)**: `config.yaml` sets `llm.mode: off` (instead of `live` in SAD §8.2). The LLM adapter operates as a stub and cache reader without requiring an API key or network calls.
- **Contract Freeze (`S0`)**: `contracts/event.schema.json`, `contracts/autowin.schema.json`, `contracts/bundle.schema.json`, and `config.yaml` keys are frozen as of tag `S0`. Any future schema extension must be logged here rather than edited silently.
