# System Architecture Document

**SwarmFork: A Crowd-Simulated Multiverse Planner That Stress-Tests a Bold Move Across Futures, Backtests Itself on Real Cases, and Rewrites the Plan to Survive**

| Field | Value |
| --- | --- |
| Document ID | SWARMFORK-SAD-001 |
| Version | 1.0 (folds in design decisions D-01 to D-12) |
| Status | Implementation ready. Open items O1–O7 (§13.4) to close at H0 |
| Event | 48-hour hackathon, domain: AI, simulation, decision support |
| Platform | One laptop, Python 3.11+, browser dashboard. **No GPU, no scraping, no hardware** |
| Language | Python (engine, API, backtest); plain HTML/JS dashboard (no build step, no React) |
| Fallback | Four-rung degrade ladder (§4.3) ending in a static bundle and a pre-recorded video. **The demo cannot hard-stop.** |
| Pitch line | "Don't guess one future. Simulate 500 people across every future, check the simulator against history, then fix the plan." |

## Changes: design decisions folded into v1.0

| ID | Decision |
| --- | --- |
| D-01 | **Exhaustive tree enumeration, not MCTS.** 3 levels × 3 events = 39 nodes, about 20 ms each. Brute force is exact, simpler and easier to defend. Called "full counterfactual enumeration". |
| D-02 | **The tree is futures, the decision is the plan.** Branches are events the world may throw at the plan. Plan variants (original, Auto-Win) are compared by expected value, worst case and disaster probability across the same futures. |
| D-03 | **Hybrid engine.** NumPy for the 500 personas and diffusion. LLM only for event generation and impact scoring (about 13 calls per full run), persona voice (on click) and plan rewrite (on click). |
| D-04 | **Event Template Library (30 events) with preset impact vectors** is a full replacement for the LLM event generator. The system works with `LLM=off`. |
| D-05 | **Backtest on real cases is a core feature**, not a stretch. Direction-of-outcome on 3 historical cases, parameters frozen before scoring. |
| D-06 | **Sensitivity analysis** (perturb weights, seeds, diffusion) reports how stable the ranking and direction are. |
| D-07 | **Case briefs are anonymized** (no company names or dates) to reduce LLM memorization of the known outcome. Residual contamination is disclosed. |
| D-08 | **Mitigation effects are clamped.** A plan rewrite can dampen negative shocks by at most 50%. The LLM cannot "magic away" a backlash. |
| D-09 | **Event log (`events.jsonl`) is the single source of truth** for the dashboard, benchmarks and replay. |
| D-10 | **Every run can be exported as a static bundle** (one JSON). The dashboard reads a bundle with no backend. |
| D-11 | **Every number carries a mode label:** `live`, `replay`, `template`, `scripted`. |
| D-12 | **No React, no MCTS, no UMAP.** PCA for dot layout, D3 vendored locally for the tree, plain Canvas for the dots. |
| D-13 | **Output guarantee.** Every stage always returns a valid, schema-conforming output, never an exception or blank screen. A failure returns the fallback output plus a `degraded: true` flag and a reason (§4.4). |

---

# 1. Executive Summary

Organizations launch price changes, feature changes and policies without a way to forecast second-order effects: competitor counter-moves, viral backlash and social contagion. Focus groups are slow. A single LLM saying "Timeline B scores 78/100" is arbitrary and cannot be checked.

SwarmFork takes a bold move in plain text. It builds a tree of plausible futures (launch, then a media or competitor shock, then a counter-move). Inside every branch, 500 synthetic people react through trait vectors, influence each other on a small-world graph, and produce measurable approval, churn and polarization. The system ranks plans under all futures, then **Auto-Win** rewrites the plan against the worst objections and re-simulates it.

Three claims, each backed by a measurement:

1. **Not one guess, a distribution.** Every plan gets expected value, worst case and disaster probability over 39 enumerated futures, computed from crowd dynamics, not an LLM score.
2. **Checked against history.** The same pipeline, with parameters frozen, is run on 3 anonymized real cases. Direction-of-outcome accuracy is reported honestly (n = 3, anecdotal, labeled as such).
3. **Stable, not arbitrary.** A sensitivity sweep shows how often the verdict survives ±20% perturbation of weights and different random seeds.

**Not claimed:** forecasting the real future, calibrated population models, statistical significance from 3 cases, novelty over AgentSociety or OASIS (to be verified, Appendix C). The framing is "calibrated-style plausibility check with a backtest", not "predicts the market".

# 2. Scope and Requirements

## 2.1 Tier 1 (Mandatory MVP, demoable by H28)
- Persona generator: 500 personas, 6 traits, PCA 2D layout, small-world graph.
- Vector reaction engine plus 2-step diffusion, under 50 ms per node.
- Event Template Library (30 events) and schema-validated LLM event generator with retry and template fallback.
- Full tree enumeration (depth 3, 3 children; depth 2 switch).
- Plan metrics: expected value, worst case, P(disaster).
- FastAPI backend with WebSocket event stream; CLI that does the same job.
- Dashboard: D3 tree (left), 500-dot canvas (right), click-branch sync, click-dot persona card.
- Event log, static bundle export and loader, `LLM=off` mode.
- Three crowd presets: Tech Consumers, Campus Gen-Z, Enterprise Buyers.

## 2.2 Tier 2 (Proof, finish by H36)
- **Auto-Win** plan rewrite with clamped mitigation, re-simulated as a new plan.
- **Backtest** on 3 anonymized historical cases with frozen parameters (§7.9).
- **Sensitivity sweep** with ranking-stability plot (§7.10).
- Cached presets and offline replay (`make demo-replay`).
- Ablation: single-shot LLM vs flat crowd (depth 1, no diffusion) vs full SwarmFork, on the backtest cases.

## 2.3 Tier 3 (Stretch, cut first)
- Viral ripple rings animation on influencer flips.
- Persona-count ablation (100 vs 500) and depth ablation (1 vs 2 vs 3).
- A fourth backtest case (reserve).
- Judge-typed custom move with a live LLM run (cached fallback if it fails).

## 2.4 Out of Scope
- Real user data, scraping, live web sources.
- Claims of forecast accuracy or statistical validation.
- Multi-user auth, cloud deployment, database server.
- Reinforcement learning, MCTS, UMAP, GPU work.

## 2.5 Requirements

| ID | Tier | Requirement | Acceptance |
| --- | --- | --- | --- |
| R1 | 1 | Persona generator | 500 personas per preset; seeded, reproducible; trait histograms plotted; JSON saved |
| R2 | 1 | Reaction + diffusion engine | One node simulated in under 50 ms; unit tests: monotonicity, bounds [-1, 1], same seed gives same output |
| R3 | 1 | Event generator, schema-safe | Output validates against `event.schema.json`; 2 retries, then template fallback; zero crashes on 50 malformed outputs (fuzz test) |
| R4 | 1 | Template library | 30 events, each with impact vector; covers competitor, media, influencer, regulator, rumor, early-adopter types |
| R5 | 1 | Tree enumeration | Depth 3 builds 39 nodes in under 3 s with `LLM=off`; depth 2 in under 1 s |
| R6 | 1 | Plan metrics | Expected value, worst case, P(disaster) computed from leaf values; unit tests on a hand-built tree |
| R7 | 1 | Backend + CLI | `make run MOVE="..."` and the API produce the same JSON bundle |
| R8 | 1 | Dashboard | Tree and crowd map sync on click; persona card on dot click; works from a bundle with no backend |
| R9 | 1 | Degrade ladder + output guarantee | Each rung (§4.3) demonstrated by a test that kills the layer above it; `test_output_guarantee` passes (§4.4) |
| R10 | 1 | Event log | Every action emits an event; dashboard and exports are rebuilt from `events.jsonl` only |
| R11 | 2 | Auto-Win | Produces a new plan variant; mitigation clamp enforced by test; variant ranked against original with same futures |
| R12 | 2 | Backtest | 3 cases, frozen params, direction table and worst-branch table in `results/backtest.md` |
| R13 | 2 | Sensitivity | 100 perturbed runs; top-branch stability and direction stability reported |
| R14 | 2 | Offline replay | `make demo-replay` runs the full demo with Wi-Fi off |
| R15 | 2 | Reproducible | New clone to working demo in under 15 minutes |
| R16 | 3 | Ripple animation, extra ablations | Achieved or marked not achieved |

## 2.6 Traceability to Judging Criteria

| Criterion | Evidence | Section |
| --- | --- | --- |
| Novelty | Crowd dynamics as the reward signal for scenario-tree search; plan rewrite against emergent objections | §7.3–§7.8 |
| Research value | Backtest, sensitivity sweep, ablation of single-shot vs flat vs full | §7.9–§7.11 |
| Wow factor | Split-screen live demo, click any dot, Auto-Win turns red clusters green | Appendix A |
| Feasibility | No GPU, `LLM=off` works, four-rung fallback, cut line | §4.3, §9 |
| Honesty | Labels, clamps, disclosed contamination, n = 3 stated | §7.9, §13 |

# 3. Problem Statement and Approach

| Option | Strength | Weakness | Decision |
| --- | --- | --- | --- |
| One LLM scores each branch | Trivial to build | Arbitrary, uncheckable, judges dismiss it | Rejected as the engine; kept as an ablation baseline |
| LLM call per persona per branch (6,000 calls) | "Real" agents | Slow, costly, fragile | Rejected |
| Flat poll: 500 personas react once (CrowdPulse) | Simple, fast | No second-order effects | Kept as ablation baseline |
| MCTS over the tree | Sounds advanced | 27 leaves, brute force is exact | Rejected (D-01) |
| **Hybrid: vector crowd + enumerated futures + clamped plan rewrite + backtest** | Fast, checkable, demoable | Parameters are assumptions | **Chosen** |

# 4. System Architecture

```
 Judge browser (dashboard: D3 tree | Canvas dots | persona card | metrics)
        |  HTTP + WebSocket              ^ or: reads results/bundles/*.json (no backend)
        v                                |
+--------------------------------------------------------------------+
| Orchestrator (FastAPI :8000)                                       |
|  run API | event bus -> runs/<id>/events.jsonl | bundle exporter     |
|  +-----------+ +-----------+ +-----------+ +----------+ +--------+  |
|  | Persona   | | Event     | | Tree      | | Plan     | | Backtest| |
|  | + Crowd   | | generator | | enumerator| | metrics  | | + Sens. | |
|  | engine    | | (LLM or   | | (3x3x3)   | | + Auto-  | |         | |
|  | (NumPy)   | | templates)| |           | | Win      | |         | |
|  +-----------+ +-----------+ +-----------+ +----------+ +--------+  |
|  LLM adapter: live / record / replay / off  +  token + cost meter   |
+--------------------------------------------------------------------+
```

## 4.1 Layers

| Layer | Component | Tier |
| --- | --- | --- |
| Population | Persona generator, graph, PCA layout | 1 |
| Dynamics | Reaction + diffusion engine | 1 |
| Futures | Event generator, template library, tree enumerator | 1 |
| Decision | Plan metrics, Auto-Win | 1 / 2 |
| Validation | Backtest, sensitivity sweep, ablation | 2 |
| Control | Orchestrator, event bus, bundle exporter | 1 |
| Presentation | Dashboard, replay | 1 / 2 |

## 4.2 Design Principles
- The LLM proposes; deterministic code validates. Anything the LLM returns passes schema and clamps or is discarded.
- Every layer is testable without the layer above; the engine is pure functions plus a seed.
- Every action emits an event. Nothing important is only printed.
- Every result carries a mode label (D-11).
- **Fail down, never fail stop.** Unknown output, timeout or missing key moves to the next rung of the ladder.

## 4.3 LLM Strategy and Degrade Ladder

| Mode | Behavior | Used for |
| --- | --- | --- |
| `live` | Real API calls; responses written to cache | Demo, backtest |
| `record` | Same as live, forces cache write | Golden run |
| `replay` | Responses served from cache by request hash | Offline demo, tests |
| `off` | Template library only, no LLM | Unit tests, emergency |

**Degrade ladder** (automatic, logged as `fallback.step`):

| Rung | State | What the audience sees |
| --- | --- | --- |
| 1 | Live LLM works | Full demo |
| 2 | LLM slow or failing → cache hit by request hash | Same demo, label `replay` |
| 3 | No cache hit → Template Event Library | Same demo, label `template`; persona voice uses stored templates |
| 4 | Backend or browser problem → static bundle + `python -m http.server` | Dashboard from file, no API |
| 5 | Everything down → pre-recorded 90 s video + printed screenshots | Narrate over the video |

Provider adapter has one method (`complete`); the default is configurable (O1). A hard budget cap (`max_usd`) falls to rung 2 or 3 instead of stopping.

## 4.4 Output Guarantee (every stage always outputs something valid)

Rule: **no stage may raise to the user or return empty.** Each stage is wrapped; on any error it returns its fallback output, sets `degraded: true`, records `reason`, and emits `fallback.step`. The UI shows a small "degraded: <reason>" badge, never an error page.

| Stage | Normal output | Guaranteed fallback output | Backup copy |
| --- | --- | --- | --- |
| Personas | 500 personas, seeded | Cached persona JSON for the preset | `data/presets/<name>.personas.json` committed |
| Event generation | 3 validated LLM events | 3 template events (diversity-checked) | `event_templates.json` |
| Node simulation | Metrics + 500-float state | Parent state with event applied, no diffusion | Last good node state |
| Tree | 39-node tree | Depth-2 tree, then depth-1 tree | Saved bundle for the move/preset |
| Plan metrics | Expected, worst, P(disaster) | Worst case from available leaves | — |
| Persona voice | LLM sentence | Template reason text | Stored per-segment templates |
| Auto-Win | LLM variant, clamped | One of 3 template mitigations, labeled `scripted` | Pre-saved variant in the bundle |
| Backtest | 3-case table | Table with finished cases only, "not run" for the rest | Last `backtest.md` |
| Sensitivity | 100-run stability plot | Fewer runs, labeled with N | Last saved figure |
| Dashboard data | Live stream | Bundle file, then screenshots | `results/bundles/*.json`, `results/figures/` |
| Final deliverable | Live demo | Replay, then static bundle, then video | Video in 2 places |

**Output artifacts always written per run** (even when degraded): `events.jsonl`, `bundle.json`, `summary.md` (move, plan metrics, mode labels, degraded flags). A run that crashes midway still writes a partial bundle from `events.jsonl`.

**Test:** `tests/e2e/test_output_guarantee.py` kills the LLM, corrupts one event, deletes the cache and truncates a node, then asserts a valid bundle and summary still come out.

# 5. End-to-End Dataflow

1. Judge enters a move (or picks a preset) and a crowd profile.
2. Orchestrator loads or generates 500 personas (seeded) and the graph.
3. Root node: the launch event is scored into a 6-dim impact vector (LLM, or template match). Crowd state `s₀` is simulated.
4. For each non-leaf node: generate 3 events (LLM returns events with impact vectors and probabilities in one call; fallback to templates). Each child inherits the parent's crowd state, applies the event, runs diffusion, and stores metrics and the 500-float state.
5. Leaf values are aggregated into plan metrics. Events stream to the dashboard.
6. Judge clicks a node: dots swarm to that node's state. Judge clicks a dot: persona card (template text first, LLM voice if available).
7. **Auto-Win** reads top objections, produces a plan variant, simulates it over the same futures, and shows the metric delta.
8. Everything is written to `events.jsonl` and exported as a bundle.

## 5.1 Time Budget (design goals, not measurements)

| Step | Goal |
| --- | --- |
| Persona generation (cached) | under 1 s |
| One node simulation | under 50 ms |
| Full depth-3 tree, `LLM=off` | under 3 s |
| Full depth-3 tree, live LLM (13 parallel-able calls) | 10–25 s; progress streams as nodes appear |
| Persona voice | under 3 s, template fallback instant |
| Auto-Win | under 15 s |

# 6. Component Allocation

| Component | Language | Notes |
| --- | --- | --- |
| Persona + graph + PCA | Python (NumPy, NetworkX, scikit-learn) | Seeded |
| Crowd engine | Python (NumPy) | Pure functions |
| Event generator + templates | Python (pydantic, httpx) | JSON schema validated |
| Tree + metrics | Python | Pure functions |
| API + bus | FastAPI, WebSocket | Optional; CLI covers everything |
| Dashboard | HTML, JS, D3 (vendored), Canvas | No build step |
| Backtest + sensitivity | Python, matplotlib | One command regenerates all figures |

# 7. Subsystem Specifications

## 7.1 Persona Generator
- 500 personas per preset, seeded (`seed` in config).
- Six traits in [0, 1]: `price_sens`, `tech_savvy`, `risk_tol`, `loyalty`, `influence`, `media_exposure`.
- Each preset defines per-trait Beta distributions and 3–4 segments (e.g. Campus Gen-Z: students, hostel influencers, part-time earners). Segment mixes are documented assumptions, not measurements.
- 2D layout: PCA of the trait vectors plus small jitter. Same persona keeps its position across all nodes.
- Persona bio is generated from templates (age band, segment, top 2 traits) with no LLM.
- Initial stance `s₀ᵢ` ∈ [-1, 1] from a preset-specific distribution (default mean +0.3, std 0.25).

## 7.2 Social Graph
- Watts–Strogatz small world: n = 500, k = 6, p = 0.1.
- Edge weights proportional to the source's `influence`; top 5% by influence are "influencer" nodes.

## 7.3 Reaction and Diffusion (pure functions)

Event impact vector `v ∈ [-1, 1]⁶` (one weight per trait) and magnitude `m ∈ [0, 1]`.

```
reaction:   Δᵢ = m · tanh( γ · Σₖ vₖ · (2·tᵢₖ − 1) ) · (1 − inertiaᵢ),   inertiaᵢ = 0.3 + 0.4 · loyaltyᵢ
update:     sᵢ ← clip( sᵢ + Δᵢ, −1, 1 )
diffusion (2 steps):  sᵢ ← (1 − λ)·sᵢ + λ · ( Σⱼ Aᵢⱼ · wⱼ · sⱼ ) / ( Σⱼ Aᵢⱼ · wⱼ )
              negative bias: negative neighbor contributions scaled by β = 1.3
defaults:   γ = 1.5, λ = 0.25, β = 1.3, steps = 2
```

Node metrics:
- `approval` = share of personas with s > 0.2
- `churn` = share of personas with s < −0.4
- `polarization` = std(s)
- `value R` = approval − 1.5 · churn
- `disaster` = churn > 0.30

All defaults live in `config.yaml`. They are assumptions, labeled as such in the UI and the results.

## 7.4 Event Generator
- One LLM call per non-leaf node. Input: plan text, path so far, crowd profile summary, the 6 trait names. Output: 3 events as JSON.
- `contracts/event.schema.json`:

```json
{
  "name": "string, max 60 chars",
  "type": "competitor | media | influencer | regulator | rumor | early_adopter | internal",
  "description": "string, max 240 chars",
  "probability": "number 0..1",
  "magnitude": "number 0..1",
  "impact": {"price_sens": -1..1, "tech_savvy": -1..1, "risk_tol": -1..1,
             "loyalty": -1..1, "influence": -1..1, "media_exposure": -1..1}
}
```

- Validation: pydantic. On failure, retry up to 2 times with the error text. Then use the template library.
- Probabilities in a sibling set are renormalized to sum to 1. Clamp magnitude to [0.05, 0.9].
- Seed events with diversity: at least one negative and one positive event per sibling set (post-check; else swap in a template).

## 7.5 Event Template Library
- 30 events in `data/event_templates.json`, same schema as §7.4.
- Types: competitor undercut, competitor free tier, viral rumor, influencer praise, influencer rant, media exposé, regulator warning, early-adopter hype, support outage, price match, loyalty reward, etc.
- Matching: keyword and type scoring against the plan text; fallback to a seeded random pick with diversity constraint.
- With `LLM=off` the system still builds a full tree, and every demo path works.

## 7.6 Tree Enumerator
- Depth 3, branching 3. Depth is a config switch (solo profile default: 2).
- Node stores: id, parent id, event, metrics, crowd state (500 floats, `float16` in bundles).
- Nodes are computed breadth-first; child sets within a level are independent and can be computed in parallel.
- Path probability = product of normalized sibling probabilities.

## 7.7 Plan Metrics
- `expected_value` = Σ over leaves (path probability × R).
- `worst_case` = min leaf R, with the worst path displayed.
- `p_disaster` = Σ path probability of leaves with `disaster = true`.
- `top_objections` = per-segment and per-trait summary of the personas with s < −0.4 in the worst leaf, plus their template reasons.

## 7.8 Auto-Win (plan rewrite)
1. Collect `top_objections` from the 3 worst leaves.
2. LLM returns JSON: `revised_plan_text`, `launch_impact` (6-dim, magnitude), `shock_dampening` ∈ [0, 0.5], `rationale`.
3. **Clamp:** `shock_dampening` is clamped to ≤ 0.5 by code. `launch_impact` goes through the same schema validation.
4. The variant is simulated over the **same event set** as the original (same events, same seeds). Only the plan-side parameters change.
5. Output: side-by-side metrics; expected, worst, P(disaster), and cluster color shift on the map.
6. Fallback: three hand-written mitigation templates (grandfathering, student exemption, proactive messaging) with fixed vectors.
7. UI label: "mitigation effects are estimates; see sensitivity band".

## 7.9 Backtest Protocol (the credibility feature)

**Cases (direction known from public history; verify exact figures from primary sources before citing):**

| Case | Anonymized brief | Known direction |
| --- | --- | --- |
| **B1 Dev** | A streaming company raises the combined DVD + streaming price sharply and announces a split of its two services into separate brands | Strong backlash; large subscriber loss and a sharp stock drop |
| **B2 Test** | A large streaming company restricts password sharing and adds paid extra-member plans, amid heavy online backlash | Online anger, but net subscriber growth afterward |
| **B3 Test** | Three major Indian mobile operators raise prepaid tariffs by about 11–25% within days of each other; one state-owned operator does not | Private operators lose subscribers; the state-owned operator gains |
| B4 Reserve | A music streaming service raises its monthly price; competitors stay flat | Mild or negligible churn (verify before use) |

**Why these three:** B1 is a clean negative (backlash), B2 is a **counter-case** where naive models over-predict backlash, B3 has a **competitor counter-move and switching** and is relatable to Indian judges.

**Rules (pre-registered in `results/backtest_protocol.md` before any case is scored):**
1. Briefs are anonymized (no names, no dates, no currency amounts that identify the company). Contamination is still possible and is disclosed.
2. Parameters (γ, λ, β, trait distributions) are tuned **only on B1** (dev). Commit the config as tag `S-freeze`. B2 and B3 are scored once with that config.
3. Launch impact vectors come from the Trait-Impact Scorer on the brief, **cached before** the real outcome is looked at.
4. Predicted direction = sign of `median leaf Δ(net loyalty)` relative to the starting state; magnitude ranking is secondary.
5. Compare three systems on each case: single-shot LLM ("predict the direction"), flat crowd (depth 1, no diffusion), full SwarmFork.
6. Report a table of predicted vs known direction per system. If SwarmFork gets 2/3 or less, **say so**. Add a "what the model got wrong" paragraph.
7. Language used: "directionally consistent on k of 3 cases; n is too small for statistics".

## 7.10 Sensitivity Sweep
- 100 runs per case/preset. Perturb: γ, λ, β (±20%), trait distribution means (±0.05), persona seed, graph seed.
- Report: (a) % of runs where direction label is unchanged, (b) % where the top-ranked plan between original and Auto-Win is unchanged, (c) mean rank correlation (Kendall τ) of the leaf ordering.
- Plot: histogram of expected value with the base run marked.
- If stability is low, report that. It is itself a finding.

## 7.11 Ablation (Tier 2)
- A1: single-shot LLM vs flat crowd vs full SwarmFork on the backtest cases (§7.9).
- A2 (Tier 3): depth 1 / 2 / 3.
- A3 (Tier 3): 100 vs 500 personas.
- Output CSV per ablation and one summary plot.

## 7.12 Orchestrator, Event Log, Bundle
- Event types: `run.start`, `personas.ready`, `node.expanded`, `llm.call`, `fallback.step`, `tree.done`, `metrics.ready`, `autowin.start`, `autowin.done`, `run.end`.
- Bundle (`results/bundles/<name>.json`): move text, config, personas (traits, xy, segment, bio), edges (optional), nodes (event, metrics, state as `float16` list), plan metrics, labels, Auto-Win variant.
- Dashboard loads a bundle or streams live; both go through the same renderer.

## 7.13 Dashboard (plain HTML/JS, D3 and Chart.js vendored locally, no CDN)
- Left: D3 tree. Colors: emerald (high R), amber, crimson (disaster). Node label: approval %, churn %, polarization.
- Right: Canvas with 500 dots. Click a node → dots tween to that node's state colors (green = stays, red = leaves, grey = neutral).
- Click a dot → persona card: bio, traits, stance trajectory, reason (template text; LLM voice if available).
- Top bar: move input, preset dropdown, mode label, **Run**, **Auto-Win**, **Load bundle**.
- Metrics panel: expected, worst, P(disaster) for each plan variant.
- Backtest tab: table of predicted vs known direction. Sensitivity tab: stability plot.
- Fallback views: if Canvas is slow, drop to 200 dots; if D3 fails, indented text tree.

## 7.14 Safety and Honesty
- No real personal data; personas are synthetic.
- Clamps on mitigation (D-08).
- Mode labels everywhere; no scripted number shown as live.
- "Assumption" badge on all default parameters.
- No claim of predicting real outcomes.

# 8. Interfaces and Configuration

## 8.1 API
- `POST /api/run` body `{move, preset, depth, mode, seed}` returns `{run_id}`
- `GET /api/run/{id}` returns the bundle
- `WS /ws/{id}` streams events
- `GET /api/node/{run}/{node}` returns the node state
- `POST /api/persona/voice` body `{run, node, persona_id}` returns text (falls back to the template)
- `POST /api/autowin` body `{run}` returns the variant bundle
- `GET /api/bundles` lists saved bundles

## 8.2 `config.yaml`

```yaml
seed: 42
personas: 500
depth: 3
branching: 3
gamma: 1.5
lambda: 0.25
beta: 1.3
diffusion_steps: 2
approval_threshold: 0.2
churn_threshold: -0.4
disaster_churn: 0.30
churn_weight: 1.5
mitigation_clamp: 0.5
llm:
  mode: live        # live | record | replay | off
  provider: ""      # O1
  model: ""
  max_usd: 5.0
  retries: 2
  timeout_s: 20
```

## 8.3 CLI

```
make run MOVE="Charge Rs 99/month for UPI transfers over Rs 5000" PRESET=tech
make demo-static        # python -m http.server on results/bundles + dashboard
make demo-replay        # replay mode, no network
make backtest           # runs B1-B3, writes results/backtest.md
make sensitivity        # 100 perturbed runs, writes results/sensitivity.*
make results            # regenerates all figures and tables
make test               # unit + contract + e2e
```

# 9. Priority Order and Cut Line

1. Crowd engine and one node simulated correctly.
2. Template Event Library plus full tree with `LLM=off`.
3. Static bundle plus dashboard split screen from a bundle.
4. Click-branch sync and click-dot persona card.
5. LLM event generator with schema validation and fallback.
6. Plan metrics.
7. Auto-Win.
8. Backtest B1–B3.
9. Sensitivity sweep.
10. Ablation A1.
11. Ripple animation, extra ablations, judge-typed move.

**Cut line:** after G2 (H16) the project is demoable from the CLI. After G3 (H28) it is submittable. Cut in this order when behind: ripple animation, A2/A3, B4, judge-typed move, ablation A1, depth 3 → depth 2, sensitivity (reduce to 30 runs). **Never cut:** the template fallback, the static bundle, the degrade ladder, mode labels, the backtest table (even with 2 cases).

# 10. Tech Stack

| Need | Choice | Backup |
| --- | --- | --- |
| Language | Python 3.11 | — |
| Math | NumPy | — |
| Graph | NetworkX | Hand-written ring-lattice rewire |
| Layout | scikit-learn PCA | NumPy SVD |
| API | FastAPI + uvicorn (no `--reload`) | CLI + static bundles |
| LLM | One provider through the adapter | `off` mode with templates |
| Validation | pydantic | `jsonschema` |
| Frontend | HTML/JS, Canvas, D3 vendored | Indented text tree, table |
| Plots | matplotlib | CSV + Chart.js |
| Tests | pytest | — |

# 11. Repository

```
swarmfork/
  README.md  Makefile  config.yaml  .env.example
  docs/        SAD.md  STATUS.md  decisions.md  device_checks.md  qa_sheet.md
  contracts/   event.schema.json  bundle.schema.json  autowin.schema.json
  data/        event_templates.json  presets/*.yaml  cases/B1.json B2.json B3.json B4.json
  swarmfork/
    llm/       adapter.py  cache.py  meter.py
    crowd/     personas.py  graph.py  engine.py
    futures/   events.py  templates.py  tree.py
    decision/  metrics.py  autowin.py
    validate/  backtest.py  sensitivity.py  ablation.py
    orchestrator/  api.py  bus.py  bundle.py
  dashboard/   index.html  app.js  tree.js  crowd.js  vendor/
  results/     bundles/  backtest.md  sensitivity.*  figures/
  runs/        golden/
  cache/       golden/
  tests/       unit/  contract/  e2e/
  scripts/     doctor.py  make_video_notes.md
```

# 12. Execution Plan (48 hours; about 40 working, last 6 are buffer)

## 12.1 Ownership

| Profile | Split |
| --- | --- |
| **Team (2–3)** | A: crowd engine, tree, metrics, tests. B: LLM adapter, events, Auto-Win, backtest, sensitivity. C: dashboard, bundles, demo, video. All share README and rehearsal. |
| **Solo** | Same order; depth default 2; drop D3 for a simple SVG tree; sensitivity at 30 runs; B1 + B2 + B3 still required. |

## 12.2 Frozen Contracts (commit at H2, tag S0)
- `event.schema.json`, `bundle.schema.json`, `autowin.schema.json`, `config.yaml` keys.
- Change by adding to `docs/decisions.md`, never by silent edit.

## 12.3 Timeline

| Hours | Phase | Tasks | Gate |
| --- | --- | --- | --- |
| 0–2 | P0 Setup | T0.1–T0.4 | G0 |
| 2–8 | P1 Crowd engine | T1.1–T1.5 | G1 |
| 8–16 | P2 Futures and tree | T2.1–T2.5 | **G2 CLI demoable** |
| 16–28 | P3 API and dashboard | T3.1–T3.6 | **G3 submit-ready** |
| 28–38 | P4 Auto-Win, backtest, sensitivity | T4.1–T4.5 | G4 |
| 38–44 | P5 Cache, presets, replay, bundles | T5.1–T5.4 | G5 freeze |
| 44–48 | P6 Polish, video, rehearsal | T6.1–T6.3 | G6 ship |

## 12.4 Tasks (timebox 1.5× the estimate, then switch to Plan B and log it)

| ID | Task | Est (h) | Done when | Plan B | Plan C |
| --- | --- | --- | --- | --- | --- |
| T0.1 | Repo, venv, deps, Makefile, ruff, pytest | 0.7 | `make doctor` green | Run with `python -m` | — |
| T0.2 | Freeze schemas and config | 0.5 | Samples validate; tag S0 | Freeze fewer fields | — |
| T0.3 | LLM adapter, cache, meter, budget | 0.8 | Fake-provider tests pass; real ping | `off` mode | Add provider later |
| T0.4 | Device checks | 0.3 | `device_checks.md` filled | — | — |
| T1.1 | Preset YAMLs, persona generator | 1.5 | 500 personas, histograms OK | 1 preset only | Hard-coded trait means |
| T1.2 | Graph + influencer flags | 0.7 | Degree stats printed | Ring lattice | Fully random graph |
| T1.3 | Reaction + diffusion engine + tests | 2.0 | Under 50 ms; tests green | Skip negative bias β | Single-step diffusion |
| T1.4 | Metrics (approval, churn, polarization, R) | 0.8 | Unit tests | — | — |
| T1.5 | PCA layout and dot export | 0.8 | `xy` saved | Random layout | Segment-based grid |
| T2.1 | Template library (30 events) | 1.5 | Schema-valid; type coverage | 15 events | 10 events |
| T2.2 | Tree enumerator (depth switch) | 1.5 | 39 nodes in under 3 s | Depth 2 | Depth 1 |
| T2.3 | LLM event generator + retry + fuzz tests | 2.0 | 50 malformed outputs, no crash | Fewer fields in schema | Templates only |
| T2.4 | Plan metrics (expected, worst, P(disaster)) | 0.8 | Hand-tree tests | Worst case only | — |
| T2.5 | Bundle exporter and CLI | 1.0 | `make run` writes a bundle | JSON dump of nodes | Print table |
| T3.1 | FastAPI endpoints and event bus | 1.5 | Run via API equals CLI | Poll `GET` every 1 s | Skip API, use static |
| T3.2 | Dashboard skeleton, bundle loader | 1.5 | Loads a bundle offline | Plain tables | Screenshots in HTML |
| T3.3 | D3 tree with metric labels | 2.0 | Click selects node | Text tree | Table of leaves |
| T3.4 | Canvas crowd map with tween | 2.0 | Dots recolor on click | Instant recolor | Heatmap grid |
| T3.5 | Persona card + voice (template, LLM) | 1.2 | Card for any dot | Template only | Static card |
| T3.6 | Metrics panel, mode badges, controls | 1.0 | Mode label visible | Text only | — |
| T4.1 | Auto-Win with clamp + templates | 2.0 | Variant ranked vs original | Template mitigations only | Show hand-made variant labeled `scripted` |
| T4.2 | Backtest protocol, briefs, B1 tune | 2.5 | `S-freeze` tag created | 2 cases | B1 only, labeled single case |
| T4.3 | Backtest B2, B3 + baselines | 2.0 | Direction table | Single-shot vs full only | Table with B1–B2 |
| T4.4 | Sensitivity sweep and plot | 1.5 | Stability numbers | 30 runs | Direction stability only |
| T4.5 | Ablation A1 table | 1.0 | CSV + plot | Backtest table only | — |
| T5.1 | Golden run, record mode, cache freeze | 1.0 | `demo-replay` works offline | Static bundle | Video |
| T5.2 | Presets for demo (2 moves + 1 judge-style) | 1.0 | Bundles saved | 1 preset | — |
| T5.3 | `demo-static` and degrade-ladder tests | 1.0 | Each rung demonstrated | Rungs 3–5 only | — |
| T5.4 | Results regeneration (`make results`) | 1.0 | One command | Tables only | — |
| T6.1 | Polish, ripple rings (optional) | 1.5 | No visual glitches | Skip ripples | — |
| T6.2 | Demo video (90 s and 3 min) | 1.0 | Files saved in two places | Screen record of replay | Screenshots |
| T6.3 | README, QA sheet, rehearsal ×2, final tag | 1.5 | New clone in under 15 min | — | — |

## 12.5 Gates

| Gate | Hour | Pass condition | If not passed |
| --- | --- | --- | --- |
| G0 | 2 | Repo, doctor, contracts frozen | Freeze fewer fields |
| G1 | 8 | Engine tests green; one node under 50 ms | Drop β, single diffusion step |
| G2 | 16 | `make run` produces a full tree with `LLM=off` | Depth 2 |
| G3 | 28 | Dashboard from bundle works; click-branch and click-dot | Text tree plus table; still submit |
| G4 | 36 | Backtest table and sensitivity exist | Reduced cases or runs, labeled |
| G5 | 42 | Replay offline; bundles saved; features frozen | Static bundle plus video |
| G6 | 48 | Final tag pushed; backup copy made | — |

## 12.6 Deliverables
- Repo with tag `v1.0-submit`, README, docs, results, figures.
- Demo video (90 s and 3 min) saved in two places.
- 5 saved bundles including the golden run.
- Slides and QA sheet.

## 12.7 Working Rules (Never-Stop Protocol)
1. **Timebox.** Any task past 1.5× estimate: switch to Plan B; if that also overruns, Plan C. Log in `STATUS.md`.
2. **Never wait.** If blocked, take the next task or a buffer task (docs, tests, README, slides).
3. **Gates stop new work, not the project.** If a gate fails, cut scope per §9 and continue.
4. **Keep `main` demoable.** Commit every 30–45 min; tag at gates; push at gates and every 2 hours; second backup copy at G3, G5.
5. **STATUS.md.** Three lines every 2 hours: done, next, blocked.
6. **Cache early.** Switch to `record` at the first successful LLM run.
7. **Label everything.** `live`, `replay`, `template`, `scripted`.
8. **Never tune on test cases.** After tag `S-freeze`, B2 and B3 parameters are locked.
9. **Freeze features at H42.** After that only fixes, video and rehearsal.
10. **Two machines or two copies.** Repo plus a zip on a USB drive or cloud, and a phone hotspot ready.
11. **Panic path.** If anything fails during the demo: say "switching to the recorded run", press the replay key; the story continues.

## 12.8 Quality Standard
- Pure functions have unit tests.
- Every LLM output is validated by schema and clamps.
- Seeds are fixed in the config; random seeds are logged on every run.
- No number in slides without a result file behind it.

# 13. Verification, Risks, Debugging

## 13.1 Failure Modes and Risks

| Risk | Cause | Diagnostic | Mitigation |
| --- | --- | --- | --- |
| LLM latency, rate limit, outage | Venue network, provider | `llm.call` latencies | `record` early; `replay`; `off` templates |
| Bad JSON from the LLM | Format drift | Schema errors in the log | Retry ×2, then templates |
| "Arbitrary weights" objection | Hand-set parameters | Judge question | Sensitivity sweep; "assumption" badges; backtest with frozen params |
| Backtest does not match | Model limits or bad luck | Direction table | Report honestly; show what is wrong; keep counter-case B2 |
| Contamination in the LLM | Model knows the cases | Judge question | Anonymized briefs; disclose |
| "Circular validation" | Same simulator scores itself | Judge question | Real-world direction labels as ground truth; baselines compared on the same labels |
| "n = 3" objection | Few cases | Judge question | State it; claim "directional consistency", no statistics |
| Canvas lag | 500 dots with tweens | FPS counter | Drop to 200 dots; skip tween |
| WebSocket drop | Network, sleep | Missing events | Auto-reconnect; bundle fallback |
| Time overrun | Scope | STATUS.md | Cut line §9 |
| Wi-Fi failure | Venue | Doctor check | Replay mode, hotspot, static bundle |
| Over-claiming | Hype | Review slides | Wording rules §7.9 item 7 |
| Unverified citations | Recalled names | — | Appendix C |

## 13.2 Debugging Order
1. Persona histograms and graph degrees look right.
2. One node: reaction → diffusion → metrics, with a fixed seed.
3. `LLM=off` full tree builds.
4. Bundle validates against schema.
5. Dashboard renders from a bundle.
6. Live LLM events validate.
7. Auto-Win clamp holds.
8. Backtest and sensitivity scripts run from a clean clone.

## 13.3 Evaluation Plan (goals, not promises; report measured values with environment and mode)

| Metric | Source | Target |
| --- | --- | --- |
| Node simulation time | Benchmark | under 50 ms |
| Tree build, `LLM=off` | Benchmark | under 3 s |
| Schema-valid LLM events | Event log | ≥ 95% after retries; 100% with fallback |
| Backtest direction match | `backtest.md` | Report k of 3; no minimum promised |
| Sensitivity: direction stability | `sensitivity.*` | Report; goal ≥ 80% |
| Auto-Win improvement | Plan metrics | Report expected and worst-case delta; may be negative in some presets |
| Reproducibility | New clone | under 15 min |

## 13.4 Open Items

| ID | Item | Needed by |
| --- | --- | --- |
| O1 | LLM provider, API key, model names, budget | H0 |
| O2 | Team size and ownership (§12.1) | H0 |
| O3 | Hackathon rules on pre-written code and data (if forbidden, this SAD is planning only and P0 starts at event start) | Before H0 |
| O4 | Demo slot length (tune Appendix A) | H0 |
| O5 | Venue Wi-Fi; phone hotspot as backup | Day before |
| O6 | Projector resolution; test the dashboard at that size | H28 |
| O7 | Verify case facts (B1–B3) from primary sources and write them in `data/cases/*.json` with source notes | H30 |

# 14. Milestones

| Milestone | Gate | Pass condition |
| --- | --- | --- |
| M0 | G0 | Repo, doctor, contracts frozen |
| M1 | G1 | Crowd engine verified |
| M2 | G2 | Full tree via CLI |
| M3 | G3 | Dashboard submit-ready |
| M4 | G4 | Backtest and sensitivity done |
| M5 | G5 | Replay, bundles, freeze |
| M6 | G6 | Video, docs, final tag |

# 15. Definition of Done
- `make run` builds a full tree with and without the LLM.
- Dashboard shows tree and crowd map, click-branch sync, click-dot card.
- Plan metrics: expected, worst case, P(disaster) for original and Auto-Win.
- Auto-Win clamp tested.
- Backtest table for ≥ 2 cases (target 3) with frozen config tag.
- Sensitivity numbers published, even if poor.
- Degrade ladder tested rung by rung.
- Output guarantee test passes: every stage returns a valid output, and every run writes `events.jsonl`, `bundle.json`, `summary.md`.
- Offline replay and static bundle work.
- Mode labels visible; no unlabeled numbers in slides.
- README: new clone to demo in under 15 minutes.
- Tier 3 items marked achieved or not achieved.

# 16. Start Guide

## 16.1 Before H0
- Close O1–O7 (confirm O3 first).
- Install Python 3.11+ and git; create the repo; add collaborators.
- Create an API key; set a spend limit.
- Disable laptop sleep; plug in power; have a phone hotspot ready.

## 16.2 Device Checks (record in `docs/device_checks.md`)

| Check | How | Pass if | If it fails |
| --- | --- | --- | --- |
| Python | `python --version` | 3.11+ | Install via pyenv or installer |
| Packages | `pip check` | OK | Reinstall in venv |
| LLM ping | `python -m swarmfork doctor` | Returns text and tokens | Key, model, network; else `off` |
| Ports | 8000 free | Bind succeeds | Change config |
| Browser | Dashboard opens | Canvas renders | Use another browser |
| Offline | Wi-Fi off; `demo-replay` | Runs | Fix cache path |
| Disk | ≥ 2 GB free | Yes | Clean up |
| Recorder | Record 10 s | File plays | OS recorder |

## 16.3 Repository Setup

```
git init swarmfork && cd swarmfork
mkdir -p docs contracts data/presets data/cases \
  swarmfork/{llm,crowd,futures,decision,validate,orchestrator} \
  dashboard/vendor results/bundles results/figures runs/golden cache/golden \
  tests/{unit,contract,e2e} scripts
python -m venv .venv
# activate the venv, then:
pip install numpy networkx scikit-learn pydantic jsonschema pyyaml fastapi uvicorn \
            httpx websockets matplotlib pandas pytest ruff anthropic
cp .env.example .env     # add API key; .env is gitignored
git add -A && git commit -m "[T0.1] scaffold" && git tag S0-draft
```

## 16.4 First Hour
1. T0.1 scaffold, `doctor` command.
2. T0.2 write the three schemas and `config.yaml`; tag `S0`.
3. T0.3 LLM adapter with cache and meter; one real call; switch to `record`.
4. T0.4 device checks.
5. Start T1.1 (presets and personas).

---

# Appendix A: Demo Script (about 5 min; replay is the backup)

1. **Hook (20 s):** "Charge Rs 99/month for UPI transfers over Rs 5,000." One LLM guess says 78/100. Is that useful? No.
2. **Crowd (30 s):** 500 dots appear, colored by starting stance. Explain traits and graph in one sentence.
3. **Futures (45 s):** the tree grows: launch, then shock, then counter-move. Nodes color emerald or crimson with live approval, churn, polarization.
4. **Click a disaster branch (45 s):** dots swarm red; a cluster of influencer dots flips neighbors. Click one red dot: persona card explains why.
5. **Auto-Win (45 s):** read objections; new plan variant (for example, free tier plus student exemption plus proactive messaging); red clusters swing green; metrics panel shows expected, worst, P(disaster) before and after, with the "mitigation is an estimate" label.
6. **Proof (60 s):** backtest table "directionally consistent on k of 3 historical cases, parameters frozen"; sensitivity plot "verdict holds in x% of 100 perturbed runs". State the limits.
7. **Close (10 s):** pitch line.

If anything fails: press replay; if the browser fails: open the static bundle; if the laptop fails: play the video.

# Appendix B: Likely Judge Questions

| Question | Answer |
| --- | --- |
| Isn't this just an LLM guessing? | The LLM only proposes events; the outcome comes from crowd dynamics, and events have a template fallback. You can switch the LLM off and still get a full tree. |
| Why should we trust the numbers? | We don't ask you to. We backtest on 3 anonymized historical cases with frozen parameters and publish a sensitivity sweep. Limits are on the slide. |
| Circular validation? | Ground truth is the real historical direction, not the simulator's score. Baselines are scored against the same labels. |
| n = 3? | Yes. We claim directional consistency, not statistics. |
| Why not MCTS? | 39 nodes; brute force is exact and faster than UCB1 bookkeeping. |
| Are personas realistic? | Synthetic, with documented assumptions. Sensitivity shows how much the verdict depends on them. |
| What if the LLM knows the cases? | Briefs are anonymized; residual contamination is possible and disclosed. |
| Does Auto-Win just invent a fix? | Mitigation effects are clamped to 50%, simulated over the same futures, and labeled as estimates. |
| Novelty vs AgentSociety or OASIS? | Those are large-scale simulators. We pair a light crowd engine with scenario enumeration, plan rewrite and a backtest harness. (Verify before claiming anything stronger.) |

# Appendix C: Related Work to Verify Before Citing

These are recalled from memory and **unchecked**. Search each, read it, then cite or drop:
- AgentSociety (LLM-agent social simulation at scale).
- OASIS (social-media simulation with LLM agents).
- LLM-based counterfactual rollouts combined with tree search.
- Opinion-dynamics models (DeGroot, bounded-confidence) as the formal basis for the diffusion step.
- Case sources for B1–B3: company filings, regulator subscriber reports and reputable news coverage; record the source for every fact in `data/cases/*.json`.
