# Gate G2: Event Templates, Exhaustive Scenario Tree, and CLI Bundles

## 1. What we built
In Phase P2 (`T2.1`–`T2.5`), we built the 30-event Template Library (`data/event_templates.json`), keyword + diversity selector (`templates.py`), breadth-first scenario tree enumerator (`tree.py`), Pydantic schema-safe event generator with retries and a 50-output fuzz test (`events.py`), plan-level metric aggregator (`decision/metrics.py`), JSONL event bus (`bus.py`), and bundle exporter + `make run` CLI (`bundle.py`, `__main__.py`). Running `make run` now builds a complete 40-node (1 root + 39 future branches) depth-3 simulation with `llm.mode: "off"`.

## 2. Why it exists
A single crowd simulation only tests one future. By exhaustively enumerating 3 plausible world shocks across 3 levels (`3 + 9 + 27 = 39` child branches, 27 leaves), SwarmFork turns a point estimate into a distribution (`expected_value`, `worst_case`, `p_disaster`) and logs every step to `events.jsonl` so runs can be inspected, rebuilt after partial failures, or viewed offline as a self-contained bundle.

## 3. How it works, step by step
1. **Launch scoring & template pool (`templates.py`):** `score_launch_move()` maps plain-text move keywords (e.g., `charge`, `fee`, `free`, `student`) into a 6-trait root impact vector. `select_template_events()` picks 3 events from the 30-event library by keyword overlap, excluding prior branch events, ensuring at least one positive and one negative event, and normalizing sibling probabilities to `1.0`.
2. **Schema-safe event generation (`events.py`):** When an LLM adapter is active (`replay` or `record`/`live`), `generate_events()` parses JSON against `EventSchema` (`extra="forbid"`), retries up to 2 times with validation error feedback, checks polarity diversity, and falls back seamlessly to templates on any failure.
3. **Breadth-first tree enumeration (`tree.py`):** `build_tree()` starts at root `n0` (`depth=0, path_probability=1.0`) and expands breadth-first up to `depth=3`, propagating each parent's 500-persona stance vector into its 3 children and multiplying `path_probability`.
4. **Plan aggregation (`decision/metrics.py`):** `compute_plan_metrics()` aggregates the 27 leaves into `expected_value`, `worst_case`, `worst_path`, `p_disaster`, and `top_objections` (segment/trait breakdown + template reasons for churning personas).
5. **Event bus & bundle export (`bus.py`, `bundle.py`):** Every step emits to `runs/<mode>/<run_id>/events.jsonl` (`run.start`, `personas.ready`, `node.expanded`, `tree.done`, `metrics.ready`, `run.end`) and writes `bundle.json` (~339 KB), `summary.md`, and `results/bundles/<name>.json`. `rebuild_bundle_from_events()` can reconstruct a valid degraded bundle even from a truncated log.

## 4. Worked example with real numbers
Running `make run` (`MOVE="Charge Rs 99/month for UPI transfers over Rs 5000"`, `PRESET=tech`, `llm.mode="off"`):

```text
.venv/bin/python -m swarmfork run --move "Charge Rs 99/month for UPI transfers over Rs 5000" --preset tech
run_id=run-42-28544c86 mode=template degraded=False nodes=40 expected=+0.3144 worst=-0.4810 p_disaster=0.1195
```

This produced a `339K` schema-valid bundle at `results/bundles/tech_charge_rs_99_month_for_upi_transfers.json`, with expected leaf value `+0.3144`, worst-case leaf `-0.4810`, and `11.95%` disaster probability (`mode=template`).

## 5. Code map
- `data/event_templates.json` — 30 schema-valid events across all 7 types (`competitor`, `media`, `influencer`, `regulator`, `rumor`, `early_adopter`, `internal`).
- `swarmfork/futures/templates.py` — Template loader, keyword/diversity selector, probability normalizer, and launch move scorer.
- `swarmfork/futures/events.py` — Pydantic `EventSchema` validator, 2-retry loop, diversity guard, and template fallback.
- `swarmfork/futures/tree.py` — BFS scenario tree enumerator (`depth=1..3`), `float16` state quantization, and node-level fallback.
- `swarmfork/decision/metrics.py` — Leaf aggregation (`expected_value`, `worst_case`, `worst_path`, `p_disaster`, `top_objections`) and `persona_reason()`.
- `swarmfork/orchestrator/bus.py` — Append-only `events.jsonl` event bus and subscriber hook.
- `swarmfork/orchestrator/bundle.py` — End-to-end `run_simulation()`, `summary.md` writer, and `rebuild_bundle_from_events()`.
- `swarmfork/__main__.py` — CLI wiring for `python -m swarmfork run`.

## 6. Try it yourself
1. Build a full depth-3 tree from the CLI with `LLM=off`:
   ```bash
   make run
   ```
   Expected output: `nodes=40`, `mode=template`, `degraded=False`, and a new bundle under `results/bundles/`.
2. Run the full unit, contract, fuzz, and E2E test suite:
   ```bash
   make test
   ```
   Expected output: `47 passed`.
3. Inspect the generated bundle size:
   ```bash
   ls -lh results/bundles/*.json
   ```
   Expected output: bundle file around `339K` (well under the `5 MB` git limit).

## 7. Common mistakes and how we avoided them
- **Extra fields breaking strict JSON Schema:** `contracts/event.schema.json` sets `"additionalProperties": false`. Storing metadata tags inside `data/event_templates.json` would fail validation, so we kept templates strictly to the 6 schema fields and scored keyword matches dynamically over `name + type + description`.
- **Tests polluting `results/bundles/`:** Calling `run_simulation()` without `bundle_out` in tests writes into `results/bundles/`. Passing `bundle_out=tmp_path / ...` keeps test outputs isolated in pytest temp directories.
- **Partial/truncated tree runs crashing metric aggregation:** Identifying leaves dynamically (`id not in parent_ids`) and normalizing over available leaf probabilities lets `rebuild_bundle_from_events()` recover a valid `bundle.json` even from a truncated `events.jsonl`.

## 8. Check yourself
1. How many total nodes and leaf nodes are in a depth-3, branching-3 SwarmFork tree?
2. What constraint does `_enforce_diversity()` guarantee on every 3-event sibling set?
3. How many times does `generate_events()` retry malformed LLM output before falling back to templates?
4. What happens if `events.jsonl` is truncated before `tree.done` and `run.end`?
5. Why does `build_tree()` accept `fixed_children`?

**Answers:**
1. `40` total nodes (`1` root + `39` child branches) and `27` leaf nodes.
2. At least one positive-polarity event and at least one negative-polarity event (when `k >= 2`).
3. Up to `2` retries (`3` total attempts), feeding the validation error text back into the prompt each time.
4. `rebuild_bundle_from_events()` reconstructs a valid bundle from the recorded nodes, marks `degraded=True`, and computes metrics on the available leaves.
5. So Auto-Win (P4) can re-simulate a mitigated plan across the exact same future event tree as the original plan.
