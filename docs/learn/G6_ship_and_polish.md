# Gate G6: Polish, Documentation, Rehearsal, and Final Release

## 1. What we built
In Phase P6 (`T6.1`–`T6.3`), we added viral influencer ripple rings to `dashboard/crowd.js` (Tier-3 `R16`), wrote the 90-second and 3-minute walkthrough scripts in `docs/video_script.md`, wrote the clean-clone quickstart and deliverables table in `README.md`, prepared judge Q&A answers in `docs/qa_sheet.md`, and ran two end-to-end rehearsals covering `doctor`, `lint`, `test`, `demo-replay`, and `results`.

## 2. Why it exists
Even a well-engineered simulator fails a demo or handoff if a fresh reader cannot install and run it in under 15 minutes, if edge-case questions catch the presenter off guard, or if the repository lacks a reproducible rehearsal pass before tagging `v1.0-submit`.

## 3. How it works, step by step
1. **Influencer ripple animation (`dashboard/crowd.js`):** During the `280 ms` color-tween animation when selecting a branch, any top-5% influencer (`is_influencer == true`) whose stance drops below `-0.2` renders an expanding crimson ripple ring (`radius 6 -> 20 px`).
2. **Demo script (`docs/video_script.md`):** Documents exact timestamps, transitions, and real measured numbers for both a 90-second pitch and a 3-minute full walkthrough (replacing video capture per `docs/MASTER_PROMPT.md`).
3. **Judge Q&A (`docs/qa_sheet.md`) & README (`README.md`):** Summarizes clean-clone setup, mode-labeled results (`template`, `replay`, `scripted`, `manual`), honest limitations (`B2` miss, `n = 3`, `"verified": false`), and the Tier 1–3 deliverables table.
4. **Two end-to-end rehearsals:** Verifies `make doctor` (`6/6 [PASS]`), `make lint`, `make test` (`63 passed`), `make demo-replay` (`mode=replay`), and `make results` run cleanly back-to-back with zero manual edits.

## 4. Worked example with real numbers
Rehearsal #1 command chain output:

```text
SwarmFork Doctor -> 6/6 [PASS] (Python 3.14.4, port 8000 free, 950.7 GB free, llm.mode=off)
ruff check .     -> All checks passed!
pytest -q        -> 63 passed
make demo-replay -> run_id=run-42-24dd26d5 / d2356362 mode=replay degraded=False nodes=40 expected=+0.3030 worst=-0.7680 p_disaster=0.1388
make results     -> results regenerated: backtest=2/3 sensitivity_dir=100.0% ablation_a1_rows=9 a2_a3_rows=4
```

## 5. Code map
- `dashboard/crowd.js` — Added expanding ripple ring on negative-flipped influencers (`T6.1`).
- `docs/video_script.md` — 90-second and 3-minute demo narration scripts (`T6.2`).
- `docs/qa_sheet.md` — Grounded answers to likely judge questions (`T6.3`).
- `README.md` — Clean-clone quickstart (<15 min), measured results, and SAD §15 checklist (`T6.3`).
- `HANDOFF.md` — Complete phase summary, file map, and paste-ready resume prompt (`T6.3`).

## 6. Try it yourself
1. Run the full verification & replay rehearsal:
   ```bash
   make doctor && make lint && make test && make demo-replay
   ```
   Expected output: `6/6 [PASS]`, `All checks passed!`, `63 passed`, and `mode=replay degraded=False nodes=40`.
2. Open the offline dashboard with zero backend:
   ```bash
   make demo-static
   ```
   Open `http://localhost:8000/dashboard/` in a browser and click **Show Auto-Win Map**.
3. Check the complete git tag history from `S0` to `v1.0-submit`:
   ```bash
   git tag -l
   ```
   Expected output: `G0`, `G1`, `G2`, `G3`, `G4`, `G5`, `G6`, `S-freeze`, `S0`, `v1.0-submit`.

## 7. Common mistakes and how we avoided them
- **Reporting unverified claims in README/Q&A:** Every number in `README.md`, `docs/video_script.md`, and `docs/qa_sheet.md` is tagged with its exact mode (`template`, `replay`, `scripted`, `manual`), `B2` is reported honestly as a miss (`2 of 3`), and unverified case facts keep `"verified": false`.
- **Leaving stale generated artifacts before final tag:** Running `make results` and `make test` after our final code edit ensures all CSVs, figures, and bundles match the tagged commit.

## 8. Check yourself
1. What visual cue highlights influencers who turn negative during a branch transition?
2. Which file replaces the screen-recorded demo video in this offline build?
3. What tag marks the final submitted release?
4. What is the status of the `single_shot_llm` baseline in `data/baselines/*.json`?
5. How can a human verify the UI with zero FastAPI server running?

**Answers:**
1. An expanding crimson ripple ring (`6 -> 20 px`) drawn around gold-ringed influencer dots (`is_influencer == true && s < -0.2`).
2. `docs/video_script.md`.
3. `v1.0-submit` (alongside `G6`).
4. `manual` (`"answer": null`, reported as `"not run"` until a human pastes responses).
5. Run `make demo-static` and open `http://localhost:8000/dashboard/`.
