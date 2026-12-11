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
        +---> apply_autowin(bundle) [implemented G4]
        |       shock_dampening <= 0.5, fixed_children replay -> autowin.plan_metrics + delta
        v
  EventBus -> events.jsonl -> bundle.json + results/bundles/*.json [implemented G2]
        |
        +---> FastAPI + WS (/api/run, /api/autowin, /ws/{id}, /api/bundles) [implemented G3/G4]
        +---> Zero-CDN Dashboard (D3 tree + 500-dot Canvas + Persona Card) [implemented G3]
        |
        +---> Validation Harness & P5 Regeneration [implemented G4/G5]
                backtest.py (B1-B3 under S-freeze) -> results/backtest.{md,json}
                sensitivity.py (N=100)            -> results/sensitivity.{md,json} + sensitivity.png
                ablation.py (A1-A3)               -> results/ablation_{a1,a2_a3}.csv + ablation_a1.png
                cache/golden/ + runs/golden/      -> make demo-replay (mode=replay, offline)
                make results                      -> regenerates all backups, tables, and plots
```

## Implemented Shapes (through Gate G4)
- **`bundle["autowin"]`**: `{revised_plan_text, launch_impact, shock_dampening (<=0.5), rationale, mode, degraded, nodes[40], plan_metrics, delta {expected_value, worst_case, p_disaster}, note}`.
- **`results/backtest.json`**: `{mode, prereg_commit, full_hits, flat_hits, n_cases, rows[3]}`.
- **`results/sensitivity.json`**: `{mode, move, preset, n_runs: 100, direction_stability_pct, top_plan_stability_pct, mean_kendall_tau, expected_values[100], figure}`.
- **`results/ablation_a1.csv`**: 9 rows (`3 cases x 3 systems`: `single_shot_llm`, `flat_crowd`, `full_swarmfork`).
