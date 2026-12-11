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
        v
  build_tree(depth=3, branching=3) [implemented G2]
        |  40 nodes total (1 root + 39 branches, 27 leaves)
        v
  compute_plan_metrics(nodes, personas) [implemented G2]
        |  {expected_value, worst_case, worst_path, p_disaster, top_objections}
        |
        +---> Auto-Win (shock_dampening <= 0.5) [planned P4]
        v
  EventBus -> events.jsonl -> bundle.json + results/bundles/*.json [implemented G2]
        |
        +---> FastAPI + WS (/api/run, /ws/{id}, /api/bundles) [implemented G3]
        |
        v
  Zero-CDN Dashboard (D3 tree + 500-dot Canvas + Persona Card) [implemented G3]
    works via FastAPI (`make serve`) OR static bundle (`make demo-static`)
```

## Implemented Shapes (through Gate G3)
- **FastAPI endpoints (`swarmfork/orchestrator/api.py`)**:
  - `POST /api/run` `{move, preset, depth, mode, seed}` -> `{run_id}`
  - `GET /api/run/{run_id}` -> full bundle JSON (`bundle.schema.json`)
  - `GET /api/node/{run_id}/{node_id}` -> `{id, parent_id, depth, event, path_probability, metrics, state[500]}`
  - `POST /api/persona/voice` `{run, node, persona_id}` -> `{persona_id, node_id, stance, text, mode, degraded}`
  - `GET /api/bundles` -> `{bundles: [{name, url, size_bytes}]}`
  - `WS /ws/{run_id}` -> stream of `{type, ts, run_id, payload}`
