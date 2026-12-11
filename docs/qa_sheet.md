# SwarmFork Judge Q&A Sheet (SAD Appendix B)

1. **"Isn't this just an LLM guessing?"**
   No. The crowd outcomes (`approval`, `churn`, `polarization`, `value_r`, `disaster`) are computed deterministically by a vectorized NumPy reaction + 2-step Watts–Strogatz diffusion engine (`< 1 ms` per node). Even with `llm.mode: "off"` and zero API keys, the 30-event Template Library builds the full 40-node tree in `< 3 s` (`mode: template`).

2. **"Why should we trust the numbers?"**
   We treat default weights (`gamma=1.5, lambda=0.25, beta=1.3`) and preset trait Beta parameters as documented assumptions—labeled directly in the dashboard and reports. We backtest with frozen parameters (`S-freeze`) against 3 anonymized historical cases and publish a 100-run sensitivity sweep (`direction stability = 100.0%`, `Kendall tau = 0.9255`).

3. **"Is the backtest circular validation?"**
   No. Ground truth is historical directional outcome (subscriber gain vs loss), not the simulator's own score, and we compare `flat_crowd` and `full_swarmfork` (plus a `manual` single-shot LLM placeholder) against the same pre-registered case briefs (`b9c69c0`).

4. **"Isn't n = 3 too small?"**
   Yes—we explicitly state `n = 3` supports directional consistency only (`2 of 3` under `S-freeze`), never statistical significance. We also publish a full "What the Model Got Wrong" note on `B2` (the password-sharing counter-case where generic templates missed switching lock-in).

5. **"What if an LLM already memorized the historical cases?"**
   Briefs are anonymized (no company names, dates, or identifying currency amounts), and we explicitly disclose potential residual contamination from the coding agent authoring the pre-registered launch vectors (`"authored_by": "coding agent"`, `"verified": false` pending primary-source review).

6. **"Why exhaustive enumeration instead of MCTS?"**
   A 3-level, branching-3 tree has only `39` child branches (`27` leaves). At `< 1 ms` per node, brute-force breadth-first enumeration is exact, deterministic, and faster than UCB1 tree-search bookkeeping.

7. **"Does Auto-Win just invent a magic fix?"**
   No. `shock_dampening` is strictly clamped to `<= 0.5` (`contracts/autowin.schema.json` + `clamp_autowin_proposal()`), and the mitigated plan is re-simulated over the exact same future events (`fixed_children`) with an explicit `"mitigation effects are estimates; see sensitivity band"` label.

8. **"How is this different from AgentSociety or OASIS?"**
   Large LLM-agent platforms run expensive per-agent LLM calls. SwarmFork pairs a sub-millisecond vector crowd engine with exhaustive counterfactual branching, clamped plan rewrites, and a pre-registered backtest/sensitivity harness that runs on a laptop with zero GPU or API budget. *(Related work citations in SAD Appendix C remain to be verified from primary papers before external citation.)*
