# SwarmFork End-to-End Pipeline

This living document tracks the actual data flow and shapes across SwarmFork. Stages marked `[planned]` will be updated as each gate passes.

```text
  config.yaml + data/presets/<preset>.yaml [implemented G1]
        |
        v  generate_personas(preset, n=500, seed) + assign_pca_layout(personas, seed)
  personas: list[dict] (len=500)
        |    id, segment, bio, traits[6 in 0..1], xy[2], initial_stance, is_influencer
        |
        +---> build_social_graph(personas, k=6, p=0.1, seed) [implemented G1]
        |       SocialGraph(adj[500,500], weights[500], edges[[u,v,w]], stats)
        v
  Launch Move (str) ---> score_launch_move(move) -> root_event [implemented G2]
        |            +-> LLMAdapter (off|replay|record|live) [implemented G0]
        |            +-> generate_events() / select_template_events() [implemented G2]
        |                  3 events per parent (diversity-checked, probs sum=1.0)
        v
  build_tree(depth=3, branching=3) [implemented G2]
        |  40 nodes total (1 root + 39 branches, 27 leaves)
        |  per node: simulate_node() -> float16-quantized state[500]
        |            compute_node_metrics() -> {approval, churn, polarization, value_r, disaster}
        v
  compute_plan_metrics(nodes, personas) [implemented G2]
        |  {expected_value, worst_case, worst_path, p_disaster, top_objections}
        |
        +---> Auto-Win (shock_dampening <= 0.5) [planned P4]
        v
  EventBus -> runs/tmp/<id>/events.jsonl -> bundle.json + summary.md + results/bundles/*.json [implemented G2]
        |
        v
  FastAPI + WebSocket + Offline HTML/Canvas/D3 Dashboard [planned P3]
```

## Implemented Shapes (through Gate G2)
- **`data/event_templates.json`**: 30 objects matching `contracts/event.schema.json`.
- **`TreeResult.nodes`**: list of 40 node dicts (`depth=3, branching=3`), each with `{id, parent_id, depth, event, path_probability, metrics, state[500]}`.
- **`plan_metrics`**: `{expected_value: float, worst_case: float, worst_path: list[str], p_disaster: float, top_objections: list[dict]}`.
- **`events.jsonl`**: newline-delimited JSON records `{type, ts, run_id, payload}` (`run.start`, `personas.ready`, `node.expanded`, `fallback.step`, `tree.done`, `metrics.ready`, `run.end`).
- **`results/bundles/<preset>_<slug>.json`**: full bundle (`~339 KB` for depth-3, `500` personas, `1500` edges), schema-valid against `contracts/bundle.schema.json`.
