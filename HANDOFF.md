# HANDOFF.md

## 1. Status
- **Phase:** P0 (Setup)
- **Last gate passed:** None (working toward G0; contracts frozen at tag `S0`)
- **Last task done:** T0.2 (Frozen schemas, `config.yaml`, `docs/decisions.md`, contract tests)
- **Date and time:** 2026-12-11T13:33Z

## 2. Next 3 tasks
1. **T0.3** — Implement `swarmfork/llm/{cache,meter,adapter}.py` with fake-provider, cache hit/miss, budget cap, and degrade ladder unit tests. Done when `make test` passes offline.
2. **T0.4** — Fill `docs/device_checks.md`, write Gate G0 learning docs (`docs/learn/G0_setup_and_contracts.md`, `docs/PIPELINE.md`, `docs/GLOSSARY.md`, `docs/MATH.md`), run `make test`, tag `G0`, push to `origin`.
3. **T1.1** — Preset YAMLs (`tech`, `campus`, `enterprise`) and seeded 500-persona generator (`swarmfork/crowd/personas.py`) with trait histograms and unit tests. Done when 500 personas per preset generate reproducibly.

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
- `docs/decisions.md` — Design decisions D-01..D-13 and P0 environment/contract overrides.
- `scripts/doctor.py`, `swarmfork/__main__.py` — Diagnostics and CLI entrypoint.
- `tests/contract/test_schemas.py` — Contract tests validating `config.yaml` and the 3 frozen schemas.
- `docs/SAD.md`, `docs/MASTER_PROMPT.md`, `AGENTS.md` — Specification, execution prompt, and standing rules.

## 5. Decisions made
- **SAD vs. MASTER_PROMPT / AGENTS.md mapping:** All SAD section numbers (`§4.3`, `§4.4`, `§7.5`, `§7.9`, `§12.3`, `§12.4`, `§15`) and task IDs (`T0.1`–`T6.3`) in `docs/MASTER_PROMPT.md` match `docs/SAD.md`. Standing overrides from `AGENTS.md` and `docs/MASTER_PROMPT.md` take precedence:
  - Python `3.10+` acceptable (`AGENTS.md` §2 overrides SAD `3.11+`; host runs **Python 3.14.4**).
  - Default `llm.mode: "off"` (`AGENTS.md` §2 overrides SAD §8.2 `live`); quoted `"off"` in `config.yaml` because YAML 1.1 parses unquoted `off` as boolean `False`.
  - `T0.3` uses fake-provider/cache tests instead of a real LLM ping (`AGENTS.md` §2).
  - `T2.3` covers schema, retry logic, and fuzz tests with stubbed LLM (`MASTER_PROMPT.md`).
  - `T6.2` writes `docs/video_script.md` instead of recording video (`MASTER_PROMPT.md`).
- **Bundle schema fields:** `contracts/bundle.schema.json` requires `mode` (`live|replay|template|scripted|manual`), `degraded`, and `degraded_reason` to enforce SAD §4.4 and `AGENTS.md` §4.

## 6. Known issues
- `swarmfork/llm/` is still empty pending `T0.3`.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§4.3, §4.4, §12.4). Check `git status` and `make test`, then implement `T0.3` (`swarmfork/llm/{cache,meter,adapter}.py`) test-first via `tests/unit/test_llm_adapter.py`, committing after tests pass.
