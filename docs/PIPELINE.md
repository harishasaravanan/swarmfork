# SwarmFork End-to-End Pipeline

This living document tracks the actual data flow and shapes across SwarmFork. Stages marked `[planned]` will be updated as each gate passes.

```text
  config.yaml + data/presets/<preset>.yaml [implemented G1]
        |
        v  generate_personas(preset, n=500, seed) + assign_pca_layout(personas, seed)
  personas: list[dict] (len=500)
        |    id: int, segment: str, bio: str, traits: dict[6 floats in 0..1],
        |    xy: [float, float], initial_stance: float in [-1,1], is_influencer: bool
        |
        +---> build_social_graph(personas, k=6, p=0.1, seed) [implemented G1]
        |       SocialGraph(adj: float64[500,500], weights: float64[500],
        |                   edges: list[[u,v,w]], stats: dict)
        v
  Launch Move (str) ---> LLMAdapter (off|replay|record|live) [implemented G0]
        |                    |  cache miss / off -> fallback reason
        |                    v
        |               EventTemplateLibrary (30 events, 6-dim impact) [planned P2]
        v
  TreeEnumerator (depth=3, branching=3 => 39 nodes, 27 leaves) [planned P2]
        |  per node: simulate_node(s_parent, traits[500,6], graph, impact[6], m) [implemented G1]
        |            -> s_next: float64[500] in [-1,1] (< 1 ms)
        |  compute_node_metrics(s_next) -> {approval, churn, polarization, value_r, disaster} [implemented G1]
        v
  PlanMetrics + Auto-Win (shock_dampening <= 0.5) [planned P2/P4]
        |  {expected_value, worst_case, worst_path, p_disaster, top_objections}
        v
  EventLog (events.jsonl) + Bundle (bundle.json, schema S0) + Dashboard [planned P2/P3]
```

## Implemented Shapes (through Gate G1)
- **`config.yaml`**: scalar simulation defaults + `llm: {mode, provider, model, max_usd, retries, timeout_s}`.
- **`LLMAdapter.complete(...) -> LLMResult`**: `{text, mode, cached, degraded, reason, tokens_in, tokens_out, cost_usd}`.
- **`generate_personas(...) -> list[dict]`** (length 500) + **`personas_to_arrays(...)`**: `(traits: float64[500, 6], s0: float64[500])`.
- **`build_social_graph(...) -> SocialGraph`**: `adj: float64[500, 500]`, `weights: float64[500]`, `edges: list[[u, v, w]]` (1500 undirected edges for `k=6`), `stats: {n, edge_count, min_degree, mean_degree, max_degree, clustering, influencer_count}`.
- **`simulate_node(...) -> float64[500]`** + **`compute_node_metrics(...) -> dict`**: `{approval, churn, polarization, value_r, disaster}`.
- **`data/presets/*.personas.json`**: pre-generated backup JSONs (`mode: "template"`).
