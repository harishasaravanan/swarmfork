# SwarmFork Demo Video Script (90 s and 3 min, SAD Appendix A)

> Note: Per `docs/MASTER_PROMPT.md`, actual screen-capture video recording is skipped in this offline build; this script documents the exact 90-second and 3-minute walkthroughs backed by real measured outputs.

## A. 90-Second Pitch Script

- **0:00–0:15 — Hook:**
  "Say a fintech wants to *'Charge Rs 99/month for UPI transfers over Rs 5,000.'* A single LLM guess might give it a score of 78/100—arbitrary and uncheckable. SwarmFork doesn't guess one future: it simulates 500 synthetic people across 39 futures, checks itself against history, and rewrites the plan."
- **0:15–0:35 — Crowd & Futures Tree (`make demo-static` or `make serve`):**
  Open `http://localhost:8000/dashboard/` (`golden_upi_99.json`, `mode: replay`). Show the left D3 tree (40 nodes total: root launch + 39 branches across 3 levels, `expected = +0.3030`, `worst = -0.7680`, `P(disaster) = 13.88%`).
- **0:35–0:55 — Click-Branch Sync & Persona Card:**
  Click the crimson worst leaf. All 500 PCA-positioned dots tween smoothly to red/grey/green (`280 ms`), with red viral ripple rings on flipped gold-ring influencers. Click a red dot to inspect its trait bars, stance trajectory from `n0`, and deterministic explanation.
- **0:55–1:15 — Clamped Auto-Win (`mode: scripted`):**
  Click **Show Auto-Win Map** (`mitigation effects are estimates; see sensitivity band`). Show `shock_dampening <= 0.5` (`0.30` on `tech` template: expected value lifts `+0.3144 -> +0.7264`, `P(disaster)` drops `0.1195 -> 0.0000`) over the *exact same* futures.
- **1:15–1:30 — Proof & Limits:**
  Switch to **Backtest & Sensitivity** tab: frozen `S-freeze` backtest achieved `2 of 3` directional consistency (`B1` and `B3` matched; `B2` counter-case missed, `n = 3` directional only), and 100 perturbed runs showed `100.0%` direction/top-plan stability (`Kendall tau = 0.9255`).

---

## B. 3-Minute Full Demo Script

1. **Hook (0:00–0:20):** Contrast single-shot LLM guesses against SwarmFork's distribution over 39 counterfactual branches (`expected_value`, `worst_case`, `p_disaster`).
2. **Crowd Engine (0:20–0:50):** Point out the 500 personas (`tech`, `campus`, `enterprise`), 6 traits (`price_sens`, `tech_savvy`, `risk_tol`, `loyalty`, `influence`, `media_exposure`), Watts–Strogatz small-world graph (`k=6, p=0.1`, top 5% = 25 influencers), and `< 1 ms` per-node NumPy simulation (`0.673 ms` measured).
3. **Tree Growth & Offline Modes (0:50–1:25):** Show `mode` badges (`template` vs `replay` vs `scripted`) and explain the 4-rung degrade ladder: even with zero API key and Wi-Fi off, `make demo-replay` and the 30-event template library build the full 40-node tree in `< 3 s`.
4. **Click Disaster Branch & Dot (1:25–1:55):** Click a disaster node (`churn > 0.30`), watch clusters flip red, toggle `200-Dot Fallback` or `Text Tree Fallback` briefly to show resilience, and inspect a persona card's trajectory.
5. **Auto-Win Plan Rewrite (1:55–2:25):** Show worst-leaf objections (`top_objections`) driving the mitigation selection (`student_exemption`, `grandfathering`, or `proactive_messaging`), emphasize the hard `shock_dampening <= 0.5` clamp, and display the side-by-side metric delta.
6. **Backtest, Sensitivity, & Honesty (2:25–2:50):**
   - Pre-registered at commit `b9c69c0`, frozen at `S-freeze` on `B1` dev only.
   - `2 of 3` (`B1` negative, `B3` negative matched; `B2` counter-case missed at `-0.2440` vs positive; single-shot LLM `manual` `"not run"`).
   - Sensitivity (`N=100`, ±20% weights, ±0.05 trait shifts, varied seeds): `100.0%` direction & top-plan stability, `Kendall tau = 0.9255`.
   - Ablation A2 shows depth-1 misses tail disaster (`0.0`) that depth-3 reveals (`0.1195`).
7. **Close (2:50–3:00):** *"Don't guess one future. Simulate 500 people across every future, check the simulator against history, then fix the plan."*
