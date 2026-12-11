# SwarmFork End-to-End Pipeline

This living document tracks the actual data flow and shapes across SwarmFork. Stages marked `[planned]` will be updated as each gate passes.

```text
  config.yaml + preset YAML [planned P1]
        |
        v  PersonaGenerator (seed, n=500)
  personas: list[dict] (len=500, 6 traits in [0,1]^6, xy in R^2, s0 in [-1,1])
        |
        +---> SocialGraph (Watts-Strogatz n=500, k=6, p=0.1) [planned P1]
        |       edges: sparse adjacency + influencer weights (top 5%)
        v
  Launch Move (str) ---> LLMAdapter (off|replay|record|live) [implemented T0.3]
        |                    |  cache miss / off -> fallback reason
        |                    v
        |               EventTemplateLibrary (30 events, 6-dim impact) [planned P2]
        v
  TreeEnumerator (depth=3, branching=3 => 39 nodes, 27 leaves) [planned P2]
        |  per node: reaction + 2-step diffusion (NumPy float64[500]) [planned P1]
        |  node metrics: {approval, churn, polarization, value_r, disaster}
        v
  PlanMetrics + Auto-Win (shock_dampening <= 0.5) [planned P2/P4]
        |  {expected_value, worst_case, worst_path, p_disaster, top_objections}
        v
  EventLog (events.jsonl) + Bundle (bundle.json, schema S0) + Dashboard [planned P2/P3]
```

## Implemented Shapes (at Gate G0)
- **`config.yaml`**: scalar simulation defaults + `llm: {mode, provider, model, max_usd, retries, timeout_s}`.
- **`LLMAdapter.complete(prompt, *, system="", schema_name="") -> LLMResult`**:
  - `text: str | None`
  - `mode: "live" | "replay" | "template" | "scripted" | "manual"`
  - `cached: bool`
  - `degraded: bool`
  - `reason: str | None`
  - `tokens_in: int`, `tokens_out: int`, `cost_usd: float`
- **`contracts/event.schema.json`**: `{name (<=60), type (enum 7), description (<=240), probability [0..1], magnitude [0..1], impact {6 traits in [-1..1]}}`.
- **`contracts/autowin.schema.json`**: `{revised_plan_text, launch_impact {magnitude, impact}, shock_dampening [0..0.5], rationale}`.
- **`contracts/bundle.schema.json`**: `{schema_version, run_id, move, preset, mode, degraded, degraded_reason, config, personas[], edges?, nodes[], plan_metrics, autowin?, labels}`.
