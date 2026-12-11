# HANDOFF.md

## 1. Status
- **Phase:** P0 (Setup)
- **Last gate passed:** None (contracts frozen at `S0`; working toward `G0`)
- **Last task done:** T0.3 (`swarmfork/llm/{cache,meter,adapter}.py` + unit tests)
- **Date and time:** 2026-12-11T13:35Z

## 2. Next 3 tasks
1. **T0.4** — Record `docs/device_checks.md`, write Gate G0 learning docs (`docs/learn/G0_setup_and_contracts.md`, `docs/PIPELINE.md`, `docs/GLOSSARY.md`, `docs/MATH.md`), run `make test`, tag `G0`, push to `origin`. Done when all G0 docs exist, tests pass, and `G0` is pushed.
2. **T1.1** — Preset YAMLs (`tech`, `campus`, `enterprise`) and seeded 500-persona generator (`swarmfork/crowd/personas.py`) with unit tests. Done when 500 personas per preset generate reproducibly with trait summaries.
3. **T1.2** — Watts–Strogatz small-world social graph + top-5% influencer flags (`swarmfork/crowd/graph.py`) with unit tests. Done when degree stats and influencer flags validate.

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
- `.gitignore`, `.env.example`, `pyproject.toml`, `Makefile` — Repo config and standard commands.
- `config.yaml` — Default simulation and LLM (`mode: "off"`) parameters (SAD §8.2).
- `contracts/{event,autowin,bundle}.schema.json` — Frozen JSON Schemas (tag `S0`).
- `swarmfork/llm/{cache,meter,adapter}.py` — SHA-256 request cache, USD budget meter, and degrade-ladder LLM adapter.
- `docs/decisions.md` — Design decisions D-01..D-13 and P0 environment/contract overrides.
- `scripts/doctor.py`, `swarmfork/__main__.py` — Diagnostics and CLI entrypoint.
- `tests/contract/test_schemas.py` — Contract tests for schemas and `config.yaml`.
- `tests/unit/test_llm_adapter.py` — Unit tests for cache, budget meter, and degrade ladder.

## 5. Decisions made
- **SAD vs. MASTER_PROMPT / AGENTS.md mapping:** All SAD section numbers (`§4.3`, `§4.4`, `§7.5`, `§7.9`, `§12.3`, `§12.4`, `§15`) and task IDs (`T0.1`–`T6.3`) in `docs/MASTER_PROMPT.md` match `docs/SAD.md`. Standing overrides from `AGENTS.md` and `docs/MASTER_PROMPT.md` take precedence:
  - Python `3.10+` acceptable (`AGENTS.md` §2 overrides SAD `3.11+`; host runs **Python 3.14.4**).
  - Default `llm.mode: "off"` (`AGENTS.md` §2 overrides SAD §8.2 `live`); quoted `"off"` in `config.yaml` because YAML 1.1 parses unquoted `off` as boolean `False`. `normalize_mode()` in `adapter.py` also maps `False` safely to `"off"`.
  - `T0.3` uses fake-provider/cache tests instead of a real LLM ping (`AGENTS.md` §2).
  - `T2.3` covers schema, retry logic, and fuzz tests with stubbed LLM (`MASTER_PROMPT.md`).
  - `T6.2` writes `docs/video_script.md` instead of recording video (`MASTER_PROMPT.md`).
- **Bundle schema fields:** `contracts/bundle.schema.json` requires `mode` (`live|replay|template|scripted|manual`), `degraded`, and `degraded_reason` to enforce SAD §4.4 and `AGENTS.md` §4.

## 6. Known issues
- None blocking. `run`, `backtest`, `sensitivity`, and `results` CLI subcommands are placeholders until P2/P4.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§12.4, §16.2). Check `git status` and `make test`, then execute `T0.4` (record `docs/device_checks.md`, write Gate G0 learning/living docs, tag `G0`, push) and proceed into `P1`.
