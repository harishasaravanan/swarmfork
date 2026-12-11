# Backtest Protocol (Pre-Registered, SAD §7.9)

- **Pre-registration commit hash (case briefs + hand-authored launch impact vectors):** `b9c69c0f8846939d105bad9d2d992d264482f445` (`b9c69c0`)
- **Pre-registration rule:** Case briefs (`data/cases/B1.json`, `B2.json`, `B3.json`), `"verified": false` flags, and hand-authored 6-trait `launch_event` impact vectors (`"authored_by": "coding agent"`) were committed BEFORE any backtest scoring code was written or executed.

## Cases
| Case | Role | Preset | Known Direction | Verified |
| --- | --- | --- | --- | --- |
| B1 | Dev (tuning only) | `tech` | `negative` | `false` (human verification pending) |
| B2 | Test (scored once after `S-freeze`) | `tech` | `positive` | `false` (human verification pending) |
| B3 | Test (scored once after `S-freeze`) | `campus` | `negative` | `false` (human verification pending) |

## Scoring Metric & Decision Rule
1. **Baseline starting state (`s0`):** preset-specific `initial_stance` vector (`n = 500`, `seed = 42`), with `net_loyalty(s) = approval(s) - churn(s)` (and `mean(s)` reported alongside).
2. **Predicted direction (SAD §7.9 item 4):** Sign of `median leaf delta(net_loyalty)` across all 27 leaves relative to `s0` (`> 0` -> `"positive"`, `< 0` -> `"negative"`, `== 0` -> `"neutral"`).
3. **Systems compared:**
   - **Single-shot LLM (`manual`):** Reads `data/baselines/<case>.json`; reported as `"not run"` while `"answer": null`.
   - **Flat crowd (`template`, depth 1, no diffusion):** Applies `launch_event` with `diffusion_steps = 0` (`delta_net_loyalty` vs `s0`).
   - **Full SwarmFork (`template`, depth 3, 2-step diffusion):** Runs full `build_tree` with `launch_event` from the pre-registered case file and frozen `config.yaml` (`S-freeze`).
4. **Honesty & Disclosure Rules:**
   - Tune parameters (`gamma`, `lambda`, `beta`, preset distributions) **only on B1**, then create git tag `S-freeze`. Score B2 and B3 **once** after `S-freeze`.
   - Disclose potential contamination: even though briefs are anonymized, the coding agent authoring the launch vectors may have prior knowledge of the public historical outcomes.
   - Report directional consistency as `k of 3` (`n = 3` is too small for statistical claims).
