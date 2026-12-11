# Gate G4: Clamped Auto-Win, Pre-Registered Backtest, Sensitivity, and Ablation

## 1. What we built
In Phase P4 (`T4.1`–`T4.5`), we built the **Auto-Win** plan rewriter (`autowin.py`) with a strict `shock_dampening <= 0.5` clamp and three scripted mitigation templates, the pre-registered **Backtest** harness (`backtest.py`, tagged `S-freeze` before scoring test cases `B2` and `B3`), the 100-run **Sensitivity Sweep** (`sensitivity.py`), and **Ablations A1–A3** (`ablation.py`). Together, these answer the three toughest questions judges ask: "Can you improve the plan without cheating?", "Does it align with history?", and "Are the weights stable?"

## 2. Why it exists
A simulator that only critiques a plan leaves the user stuck, while an unconstrained LLM rewrite could pretend away every backlash. Clamping `shock_dampening <= 0.5` and re-simulating over the **exact same future events** forces an honest comparison. Pre-registering anonymized historical briefs (`b9c69c0`), freezing parameters at `S-freeze`, and perturbing weights across 100 runs prevents post-hoc cherry-picking.

## 3. How it works, step by step
1. **Clamped Auto-Win (`autowin.py`):** Reads `top_objections` from the 3 worst leaves, selects a mitigation (`student_exemption`, `grandfathering`, or `proactive_messaging` in `scripted` mode, or validates + clamps LLM JSON), caps `shock_dampening <= 0.5`, and calls `build_tree(..., fixed_children=...)` over the exact original event tree.
2. **Pre-registered Backtest (`backtest.py`):** Anonymized case briefs (`B1` dev, `B2`/`B3` test, `"verified": false`) and hand-authored launch vectors were committed at `b9c69c0` before scoring code existed. `B1` passed with default `config.yaml` (`S-freeze`), then `B2` and `B3` were scored once alongside `flat_crowd` and `manual` single-shot placeholders.
3. **100-Run Sensitivity (`sensitivity.py`):** Perturbs `gamma`, `lambda`, `beta` by `±20%`, trait means by `±0.05`, and persona/graph seeds across 100 runs, measuring direction stability, top-plan stability (`Original` vs `Auto-Win`), and Kendall `tau` of the 27-leaf ranking.
4. **Ablations A1–A3 (`ablation.py`):** `A1` compares `single_shot_llm` (`manual`, `not run`), `flat_crowd` (`template`), and `full_swarmfork` (`template`) across `B1`–`B3`. `A2` (`depth 1/2/3`) and `A3` (`100 vs 500` personas) quantify why multi-step depth and crowd size matter.

## 4. Worked example with real numbers
- **Auto-Win (`mode=scripted`, `shock_dampening=0.30`)** on `"Charge Rs 99/month for UPI transfers over Rs 5000"` (`tech`, depth 3):
  - Original (`template`): `expected_value = +0.3144`, `worst_case = -0.4810`, `p_disaster = 0.1195`
  - Auto-Win (`scripted`): `expected_value = +0.7264`, `worst_case = +0.2200`, `p_disaster = 0.0000`
  - Delta: `expected_value +0.4120`, `worst_case +0.7010`, `p_disaster -0.1195`
- **Backtest (`S-freeze`, `mode=template`):** `2 of 3` directional consistency (`B1: -0.5640 -> negative` match; `B2: -0.2440 -> negative` miss vs known `positive`; `B3: -0.7140 -> negative` match). Single-shot LLM baseline: `not run (manual)`.
- **Sensitivity (`N=100`, `mode=template`):** `direction_stability = 100.0%`, `top_plan_stability = 100.0%`, `mean_kendall_tau = 0.9255`.
- **Ablation A2/A3 (`mode=template`):** Depth 1 (`4` nodes) misses tail disaster (`p_disaster=0.0, worst_case=+0.2970`), while Depth 3 (`40` nodes) surfaces tail risk (`p_disaster=0.1195, worst_case=-0.4810`).

## 5. Code map
- `swarmfork/decision/autowin.py` — `clamp_autowin_proposal()`, 3 scripted mitigation templates, and `apply_autowin()`.
- `data/cases/B{1,2,3}.json`, `data/baselines/B{1,2,3}.json` — Pre-registered case briefs (`"verified": false`) and manual baseline placeholders.
- `results/backtest_protocol.md` — Pre-registration commit hash (`b9c69c0f8846939d105bad9d2d992d264482f445`) and scoring rules.
- `swarmfork/validate/backtest.py` — `score_case_flat_crowd()`, `score_case_full_swarmfork()`, and `run_backtest()`.
- `swarmfork/validate/sensitivity.py` — `run_sensitivity()` (`N=100` perturbations + `results/figures/sensitivity.png`).
- `swarmfork/validate/ablation.py` — `run_ablation_a1()` (`results/ablation_a1.csv`, `results/figures/ablation_a1.png`) and `run_ablation_a2_a3()`.

## 6. Try it yourself
1. Re-check the frozen backtest table:
   ```bash
   make backtest && cat results/backtest.md
   ```
   Expected output: `hits=2/3 (flat=2/3)` and the honest B2 limitation paragraph.
2. Run the 100-run sensitivity sweep:
   ```bash
   make sensitivity
   ```
   Expected output: `dir_stab=100.0% plan_stab=100.0% kendall_tau=0.9255`.
3. Run the full test suite:
   ```bash
   make test
   ```
   Expected output: `60 passed`.

## 7. Common mistakes and how we avoided them
- **Peeking at B2/B3 during tuning:** Our unit test `tests/unit/test_backtest.py` deliberately scores only `B1` (`dev`) so running `make test` before `S-freeze` never leaked `B2`/`B3` results.
- **Unfair Auto-Win comparisons on different futures:** Calling `build_tree()` with a fresh seed would sample different world shocks for the mitigated plan. Passing `fixed_children` ensures both plans face identical events.
- **Hiding a backtest miss:** `B2` (the password-sharing counter-case) scored `-0.2440` (`negative`) vs known `positive`. Following SAD §7.9, we froze `S-freeze`, reported `2 of 3`, and documented why generic templates miss switching lock-in.

## 8. Check yourself
1. What is the maximum `shock_dampening` allowed by `clamp_autowin_proposal()`?
2. Which git tag froze the parameters before `B2` and `B3` were scored?
3. Why did `B2` fail in the `template` backtest, and did we re-tune after seeing it?
4. What three stability metrics does `run_sensitivity()` report?
5. What did Ablation `A2` show when comparing depth 1 vs depth 3?

**Answers:**
1. `0.5` (50% reduction of negative shock deltas).
2. `S-freeze` (after pre-registration commit `b9c69c0`).
3. `B2` predicted `-0.2440` (`negative`) vs known `positive` because generic templates under-model switching lock-in; no re-tuning was done after `S-freeze`.
4. Direction stability %, top-ranked plan stability % (`Original` vs `Auto-Win`), and mean leaf-ordering Kendall `tau`.
5. Depth 1 (`p_disaster = 0.0`) missed the cascading tail risk revealed at Depth 3 (`p_disaster = 0.1195, worst_case = -0.4810`).
