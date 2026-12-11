# HANDOFF.md

## 1. Status
- **Phase:** P1 (Crowd Engine) — **Gate G1 PASSED**
- **Last gate passed:** G1 (Crowd engine verified: 28 tests green, `< 1 ms` per node, preset backups & trait histograms generated)
- **Last task done:** T1.5 (PCA 2D layout, preset JSON backups, trait histogram plot, Gate G1 docs)
- **Date and time:** 2026-12-11T13:49Z

## 2. Next 3 tasks
1. **T2.1** — Create 30-event Template Library (`data/event_templates.json`) covering all 7 event types and deterministic keyword + diversity selector (`swarmfork/futures/templates.py`). Done when all 30 events pass `event.schema.json` and diversity/matching tests pass.
2. **T2.2** — Implement breadth-first Tree Enumerator (`swarmfork/futures/tree.py`) with depth 1/2/3 switch (`39` nodes for depth 3, `< 3 s` with `LLM=off`).
3. **T2.3** — Implement schema-validated event generator (`swarmfork/futures/events.py`) with 2 retries, template fallback, and 50-output fuzz test (LLM stubbed per `MASTER_PROMPT.md`).

## 3. How to run
- **Doctor / Lint / Test:** `make doctor`, `make lint`, `make test`

## 4. File map
- `data/presets/{tech,campus,enterprise}.yaml` — Documented Beta-trait & segment presets.
- `data/presets/{tech,campus,enterprise}.personas.json` — Committed pre-generated persona backups (`mode: "template"`).
- `results/figures/trait_histograms.png` — Trait histogram comparison plot across all 3 presets.
- `swarmfork/crowd/{personas,graph,engine,metrics,layout}.py` — Complete crowd generation, graph, reaction/diffusion, metrics, and PCA layout modules.
- `swarmfork/llm/{cache,meter,adapter}.py` — Request-hash cache, budget meter, and degrade-ladder adapter.
- `docs/learn/{G0_setup_and_contracts,G1_crowd_engine}.md` — Gate G0 & G1 learning docs.
- `docs/{PIPELINE,GLOSSARY,MATH,decisions,device_checks}.md` — Living references.
- `tests/contract/test_schemas.py`, `tests/unit/test_{llm_adapter,personas,graph,engine,crowd_metrics,layout}.py` — 28 passing tests.

## 5. Decisions made
- `_pca_2d()` uses `sklearn.decomposition.PCA` with `numpy.linalg.svd` fallback, deterministic axis sign alignment, normalization to `[-1, 1]`, and `0.03` std seeded jitter.
- All P1 engine functions are pure NumPy and clocked `0.673 ms` per 500-persona node (well under the `50 ms` Gate G1 budget).

## 6. Known issues
- `browser` check `PENDING P3`; `demo-replay` `PENDING P5`.
- `run`, `backtest`, `sensitivity`, and `results` CLI subcommands are placeholders until P2/P4.

## 7. Open questions for the human
- None currently.

## 8. Resume prompt
> Read `AGENTS.md`, `HANDOFF.md`, and `docs/SAD.md` (§7.4–§7.7, §12.4). Check `make test`, then start Phase P2 with `T2.1` (30-event Template Library `data/event_templates.json` + selector `swarmfork/futures/templates.py`), writing tests first and committing after each task.
