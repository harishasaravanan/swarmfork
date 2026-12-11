# HANDOFF.md

## 1. Status
- **Phase:** P0 (Setup)
- **Last gate passed:** None (working toward G0)
- **Last task done:** T0.1 (Repo, venv, deps, Makefile, ruff, pytest, doctor)
- **Date and time:** 2026-12-11T13:31Z

## 2. Next 3 tasks
1. **T0.2** — Freeze schemas (`contracts/{event,bundle,autowin}.schema.json`), `config.yaml`, `docs/decisions.md`, contract tests, tag `S0`. Done when sample valid/invalid payloads pass `pytest` and tag `S0` exists.
2. **T0.3** — Implement `swarmfork/llm/{cache,meter,adapter}.py` with fake-provider, cache hit/miss, budget cap, and degrade ladder unit tests. Done when `make test` passes offline.
3. **T0.4** — Fill `docs/device_checks.md`, write Gate G0 learning docs (`docs/learn/G0_setup_and_contracts.md`, `docs/PIPELINE.md`, `docs/GLOSSARY.md`, `docs/MATH.md`), run `make test`, tag `G0`, push to `origin`.

## 3. How to run
- **Setup:**
  ```bash
  python3 -m venv .venv
  .venv/bin/pip install -e ".[dev]"
  ```
- **Doctor / Lint / Test:**
  ```bash
  make doctor
  make lint
  make test
  ```
- **Run / Demo / Static bundle:** Not yet wired (`run` in P2, `demo-static` in P3).

## 4. File map
- `.gitignore` — Ignores `.venv/`, `__pycache__/`, `.env`, `cache/private/`, `runs/tmp/`, test/lint caches.
- `.env.example` — Template env file (`SWARMFORK_LLM_MODE=off`, no API key required).
- `pyproject.toml` — Package metadata, dependencies, `ruff` and `pytest` configuration.
- `Makefile` — Standard entrypoints (`doctor`, `test`, `lint`, `run`, `demo-static`, `demo-replay`, `backtest`, `sensitivity`, `results`).
- `scripts/doctor.py` — Environment and readiness diagnostics.
- `swarmfork/__main__.py` — CLI entry point (`python -m swarmfork ...`).
- `swarmfork/{llm,crowd,futures,decision,validate,orchestrator}/__init__.py` — Core Python package skeleton.
- `docs/SAD.md`, `docs/MASTER_PROMPT.md`, `AGENTS.md` — Specification, execution prompt, and standing rules.

## 5. Decisions made
- **SAD vs. MASTER_PROMPT / AGENTS.md mapping:** All SAD section numbers (`§4.3`, `§4.4`, `§7.5`, `§7.9`, `§12.3`, `§12.4`, `§15`) and task IDs (`T0.1`–`T6.3`) in `docs/MASTER_PROMPT.md` match `docs/SAD.md`. Standing overrides from `AGENTS.md` and `docs/MASTER_PROMPT.md` take precedence where noted:
  - Python `3.10+` acceptable (`AGENTS.md` §2 overrides SAD `3.11+`; host runs **Python 3.14.4**).
  - Default `llm.mode: off` (`AGENTS.md` §2 overrides SAD §8.2 `live`); no API key or networked LLM calls; `T0.3` uses fake-provider/cache tests instead of a real LLM ping.
  - `T2.3` implements schema, retry logic, and fuzz tests with stubbed LLM (`MASTER_PROMPT.md`).
  - `T6.2` writes `docs/video_script.md` instead of recording video (`MASTER_PROMPT.md`).
- **Optional `anthropic` SDK omitted:** Not installed because `AGENTS.md` §2 forbids paid/networked LLM calls; adapter is stub/cache-only.

## 6. Known issues
- Contracts (`contracts/*.json`) and `config.yaml` are pending `T0.2`; `make test` has no test files yet until `T0.2`.

## 7. Open questions for the human
- None currently (git remote `origin` is already configured and dependencies installed cleanly on Python 3.14.4).

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.4, §7.8, §7.12, §8.2, §12.2). Check `git status` and `make doctor`, then continue from the next pending task in `HANDOFF.md > Next 3 tasks` (`T0.2`), writing tests first and committing after each task.
