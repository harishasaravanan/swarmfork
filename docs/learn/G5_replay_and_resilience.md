# Gate G5: Golden Replay, Curated Bundles, Degrade Ladder, and `make results`

## 1. What we built
In Phase P5 (`T5.1`–`T5.4`), we froze the golden replay cache (`cache/golden/`) and golden run (`runs/golden/`), generated 5 curated Auto-Win bundles under `results/bundles/` (each ~484–502 KB, well under 5 MB) wired into `dashboard/app.js`, implemented the end-to-end degrade-ladder and fault-injection suite (`tests/e2e/test_output_guarantee.py`), and wired `make results` to regenerate every backup, table, and plot in one command.

## 2. Why it exists
A live demo without a frozen replay path, curated offline bundles, and tested fallbacks can collapse on a flaky network, malformed output, or truncated log. Gate G5 locks the feature set and proves empirically that killing the LLM, corrupting JSON, deleting the cache, or truncating `events.jsonl` still produces valid, labeled outputs.

## 3. How it works, step by step
1. **Golden cache & replay (`build_p5_assets.py`, `make demo-replay`):** `scripts/build_p5_assets.py` populated `cache/golden/` via `mode="record"` for the default UPI move (`13` non-leaf node requests). Running `make demo-replay` with `mode="replay"` and no network resolves all 13 cache hits cleanly (`degraded=False`).
2. **5 curated offline bundles (`results/bundles/`):** Generated 5 depth-3 bundles with Auto-Win precomputed (`golden_upi_99.json`, `tech_charge_rs_99_month_for_upi_transfers.json`, `campus_hostel_wifi_curfew.json`, `enterprise_seat_price_hike.json`, `tech_free_tier_student_waiver.json`) and listed them in `dashboard/app.js` for `make demo-static`.
3. **Degrade-ladder & output-guarantee tests (`test_output_guarantee.py`):** Verifies Rung 1 -> Rung 2 (`live` cache hit -> `replay`), Rung 2 -> Rung 3 (deleted cache + `ConnectionError` -> `template` with `degraded=True`), corrupt JSON + missing preset -> valid `bundle.json`, `events.jsonl`, and `summary.md`, truncated log -> `rebuild_bundle_from_events()`, and Auto-Win fallback (`scripted`, `<= 0.5`).
4. **One-command regeneration (`make results`):** `python -m swarmfork results` exports preset backups, `trait_histograms.png`, `backtest.{md,json}`, `sensitivity.{md,json,png}`, and `ablation_{a1,a2_a3}.csv` + `ablation_a1.png`.

## 4. Worked example with real numbers
Running `make demo-replay` and `make results` offline:

```text
.venv/bin/python -m swarmfork run --move "Charge Rs 99/month for UPI transfers over Rs 5000" --preset tech --mode replay --out runs/tmp/demo_replay_bundle.json --autowin
run_id=run-42-24dd26d5 mode=replay degraded=False nodes=40 expected=+0.3030 worst=-0.7680 p_disaster=0.1388
.venv/bin/python -m swarmfork results
results regenerated: backtest=2/3 sensitivity_dir=100.0% ablation_a1_rows=9 a2_a3_rows=4
```

All 5 bundles under `results/bundles/` measured `483.8 KB` to `502.3 KB`.

## 5. Code map
- `scripts/build_p5_assets.py` — Builds `cache/golden/`, `runs/golden/`, and the 5 Auto-Win bundles in `results/bundles/`.
- `cache/golden/*.json`, `runs/golden/golden-upi-99/` — Committed offline replay cache and golden run artifacts.
- `results/bundles/*.json` — 5 curated static bundles (`< 510 KB` each) readable by `make demo-static`.
- `dashboard/app.js` — Updated `DEFAULT_STATIC_BUNDLES` with all 5 offline bundles.
- `Makefile` — Fixed `MOVE` quoting and wired `make demo-replay` and `make results`.
- `swarmfork/__main__.py` — Added `results` subcommand regenerating all figures and tables.
- `tests/e2e/test_output_guarantee.py` — Rung-by-rung degrade ladder and fault-injection E2E tests.

## 6. Try it yourself
1. Run the offline replay demo (no network):
   ```bash
   make demo-replay
   ```
   Expected output: `mode=replay degraded=False nodes=40`.
2. Regenerate all tables, backups, and figures in one command:
   ```bash
   make results
   ```
   Expected output: `results regenerated: backtest=2/3 sensitivity_dir=100.0% ablation_a1_rows=9 a2_a3_rows=4`.
3. Run the full suite including degrade-ladder & output-guarantee tests:
   ```bash
   make test
   ```
   Expected output: `63 passed`.

## 7. Common mistakes and how we avoided them
- **Double-quoting `$(MOVE)` in `Makefile`:** Having quotes inside `MOVE ?= "..."` AND `--move "$(MOVE)"` turned the argument into `""Charge ...""` and split words in the shell. Removing the inner quotes from `MOVE ?=` fixed both `make run` and `make demo-replay`.
- **Tests polluting tracked `results/bundles/`:** Keeping `tmp_path` isolation in `test_output_guarantee.py` ensures running `make test` never mutates the 5 curated bundles.

## 8. Check yourself
1. Where does `LLMAdapter` look for golden replay hits by default?
2. How many curated bundles are committed under `results/bundles/` and what is their approximate size?
3. What happens when `generate_events()` encounters both a deleted cache and a `ConnectionError`?
4. What three files are guaranteed to exist for every run even under faults?
5. What single command regenerates preset backups, backtest, sensitivity, and ablation outputs?

**Answers:**
1. `cache/golden/` (followed by `cache/private/`).
2. `5` bundles, each around `484–502 KB` (well under the `5 MB` cap).
3. It falls back to `select_template_events()` (Rung 3), returning 3 schema-valid events with `mode="template"` and `degraded=True`.
4. `events.jsonl`, `bundle.json`, and `summary.md`.
5. `make results`.
