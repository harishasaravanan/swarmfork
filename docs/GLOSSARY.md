# SwarmFork Glossary

- **Persona**: One synthetic individual (`id` `0..499`) with a segment label, template bio, 6-dimensional trait vector in `[0, 1]^6`, fixed 2D layout coordinates `xy`, and an initial stance `s0`.
- **Trait**: One of six normalized behavioural attributes in `[0, 1]`: `price_sens`, `tech_savvy`, `risk_tol`, `loyalty`, `influence`, `media_exposure`.
- **Stance (`s_i`)**: A persona's scalar attitude toward the proposed move in `[-1, 1]`, where `s_i > 0.2` counts as approval and `s_i < -0.4` counts as churn.
- **Inertia**: Resistance to changing stance (`0.3 + 0.4 * loyalty_i`), which dampens direct reactions for loyal personas.
- **Diffusion**: Two rounds of social-network neighbor averaging (`lambda = 0.25`) on a Watts–Strogatz small-world graph (`n = 500, k = 6, p = 0.1`), where negative neighbor stances are amplified by `beta = 1.3`.
- **Event**: An external or internal shock (`competitor`, `media`, `influencer`, `regulator`, `rumor`, `early_adopter`, `internal`) with `probability`, `magnitude`, and a 6-dim `impact` vector in `[-1, 1]^6`.
- **Tree Node**: One simulated world state at depth `0..3` storing `id`, `parent_id`, `event`, `path_probability`, `metrics`, and the 500-float crowd stance vector.
- **Plan Metrics**: Summary across all tree leaves: `expected_value`, `worst_case`, `worst_path`, `p_disaster`, and `top_objections`.
- **Auto-Win**: Plan-rewrite stage that inspects `top_objections` from the worst leaves and proposes a revised plan + `shock_dampening` clamped to `<= 0.5`, re-simulated over the exact same futures.
- **Bundle**: Self-contained JSON artifact (`contracts/bundle.schema.json`) containing personas, nodes, metrics, labels, and optional Auto-Win variant so the dashboard works without a backend.
- **Degrade Ladder**: Ordered fallback chain (`live` -> `replay` cache -> `template` library -> static bundle -> script/video) ensuring no stage ever crashes or returns empty (`degraded: true` + `reason`).
- **Mode Label**: Required tag (`live`, `replay`, `template`, `scripted`, `manual`) attached to every number and bundle so provenance is never ambiguous.
