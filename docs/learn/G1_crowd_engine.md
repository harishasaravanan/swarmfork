# Gate G1: Synthetic Crowd, Small-World Graph, and Vector Engine

## 1. What we built
In Phase P1 (`T1.1`–`T1.5`), we built the synthetic population generator (`personas.py`) with three crowd presets (`tech`, `campus`, `enterprise`), a Watts–Strogatz social network (`graph.py`) that flags the top 5% influencers, a pure NumPy reaction and 2-step diffusion engine (`engine.py`), node-level metrics (`metrics.py`), and a PCA 2D layout + histogram exporter (`layout.py`). Together, these simulate how 500 synthetic people react to an event and influence each other in under one millisecond per node.

## 2. Why it exists
Asking an LLM to guess "78/100" for a plan gives an uncheckable single number with no mechanism behind it. By simulating 500 individuals with diverse traits (`price_sens`, `tech_savvy`, `risk_tol`, `loyalty`, `influence`, `media_exposure`) connected on a social graph, second-order effects like loyalty inertia and negative-weighted peer contagion emerge deterministically from transparent math.

## 3. How it works, step by step
1. **Load preset & sample personas (`personas.py`):** Each YAML preset defines Beta `(alpha, beta)` distributions for 6 traits, 3–4 weighted segments with documented trait shifts, and a starting stance distribution. A deterministic template bio is generated from age band, segment, and top 2 traits.
2. **Build small-world graph (`graph.py`):** `nx.watts_strogatz_graph(n=500, k=6, p=0.1, seed=seed)` connects each person to 6 neighbors with 10% random rewiring. The top 5% (`25` nodes) by `influence` are flagged `is_influencer = True`, and node weights `w_j = max(0.05, influence_j)` weight social pull.
3. **Compute direct reaction (`engine.py`):** `apply_reaction()` maps traits from `[0, 1]` to `[-1, 1]`, takes the dot product with the event's 6-dim impact vector `v`, squashes with `tanh(gamma * dot)`, scales by magnitude `m`, and damps by loyalty inertia (`0.3 + 0.4 * loyalty_i`). Negative deltas are optionally reduced by `min(0.5, shock_dampening)`.
4. **Run 2-step diffusion (`engine.py`):** `diffuse_stances()` blends `(1 - lambda)` of each person's stance with `lambda = 0.25` of their neighbors' influence-weighted average, multiplying negative neighbor stances by `beta = 1.3` (negativity bias) and clipping to `[-1, 1]`.
5. **Compute metrics & 2D layout (`metrics.py`, `layout.py`):** `compute_node_metrics()` computes `approval`, `churn`, `polarization`, `value_r`, and `disaster`. `assign_pca_layout()` projects the `(500, 6)` trait matrix to 2D via `sklearn` PCA (with NumPy SVD fallback) + small seeded jitter so every dot keeps fixed `(x, y)` coordinates.

## 4. Worked example with real numbers
Running `tech` (`n=500, seed=42`) on an event with `magnitude=0.7` and `impact={'price_sens': -0.8, 'tech_savvy': 0.2, 'risk_tol': -0.2, 'loyalty': -0.4, 'influence': 0.1, 'media_exposure': 0.5}`:

```text
graph_stats: {'n': 500, 'edge_count': 1500, 'min_degree': 4, 'mean_degree': 6.0, 'max_degree': 9, 'clustering': 0.4645, 'influencer_count': 25}
s0_metrics: {'approval': 0.656, 'churn': 0.006, 'polarization': 0.252401, 'value_r': 0.647, 'disaster': False}
s1_metrics: {'approval': 0.802, 'churn': 0.0, 'polarization': 0.182386, 'value_r': 0.802, 'disaster': False} elapsed_ms=0.673
```

Notice why `approval` rose from `0.656` to `0.802` in `0.673 ms`: in the `tech` preset, high `tech_savvy` and `media_exposure` (`+0.2` and `+0.5` weights) outweighed the `price_sens` (`-0.8`) penalty for most tech consumers.

## 5. Code map
- `data/presets/{tech,campus,enterprise}.yaml` — Documented Beta-trait, segment, and stance assumptions.
- `data/presets/{tech,campus,enterprise}.personas.json` — Committed pre-generated backup persona sets (`mode: template`).
- `swarmfork/crowd/personas.py` — Preset loader (with `tech` fallback) and 500-persona generator.
- `swarmfork/crowd/graph.py` — Watts–Strogatz social graph (with ring-lattice fallback) and top-5% influencer flagger.
- `swarmfork/crowd/engine.py` — Pure NumPy reaction, loyalty inertia, clamped `shock_dampening`, and 2-step diffusion.
- `swarmfork/crowd/metrics.py` — Node metrics (`approval`, `churn`, `polarization`, `value_r`, `disaster`).
- `swarmfork/crowd/layout.py` — PCA 2D dot layout (SVD fallback), backup exporter, and trait histogram plotter (`results/figures/trait_histograms.png`).

## 6. Try it yourself
1. Run the full test suite (including `< 50 ms` engine benchmark and monotonicity tests):
   ```bash
   make test
   ```
   Expected output: `28 passed`.
2. Inspect the generated backup persona JSON and trait histogram image:
   ```bash
   ls -lh data/presets/*.personas.json results/figures/trait_histograms.png
   ```
   Expected output: 3 `.personas.json` files (~200 KB each) and `trait_histograms.png`.
3. Time a single 500-persona node step in Python:
   ```bash
   .venv/bin/python -c "import time; from swarmfork.crowd.personas import *; from swarmfork.crowd.graph import *; from swarmfork.crowd.engine import *; p=generate_personas(load_preset('tech'),500,42); g=build_social_graph(p,seed=42); t,s=personas_to_arrays(p); v=impact_dict_to_vector({'price_sens':-0.8}); t0=time.perf_counter(); simulate_node(s,t,g,v,0.7); print(f'{(time.perf_counter()-t0)*1000:.2f} ms')"
   ```
   Expected output: under `5 ms` (budget `< 50 ms`).

## 7. Common mistakes and how we avoided them
- **Zero-degree division in diffusion:** If an isolated node has no edges (`denom == 0`), dividing `(adj @ (weights * eff)) / denom` produces `NaN`. We guard with `has_neighbors = denom > 0.0` and keep isolated nodes' stances unchanged (`test_diffusion_negativity_bias_and_zero_degree_safety` verifies this).
- **PCA axis sign flips across BLAS/SVD versions:** PCA eigenvectors are unique only up to sign (`±1`), which can flip the map across runs. `_pca_2d()` aligns each component's largest-magnitude loading to be positive before adding seeded jitter.
- **Unclamped mitigation shock dampening:** Passing `shock_dampening=0.95` must never erase a negative shock; `apply_reaction()` strictly clamps dampening to `min(0.5, mitigation_clamp)`.

## 8. Check yourself
1. How many personas out of 500 are flagged as `is_influencer = True`?
2. What does `inertia_i = 0.3 + 0.4 * loyalty_i` do when a persona has `loyalty = 1.0`?
3. Why does `diffuse_stances()` multiply negative neighbor stances by `beta = 1.3`?
4. When does `compute_node_metrics()` set `disaster = True`?
5. Why does `assign_pca_layout()` run once on traits instead of per tree node?

**Answers:**
1. `25` personas (`5%` of `500`).
2. `inertia_i = 0.7`, so `(1 - inertia_i) = 0.3` — loyal personas move only `30%` of the raw shock amplitude.
3. To model negativity bias (`D-03`/`§7.3`): negative social feedback spreads `1.3x` stronger than positive feedback.
4. Strictly when `churn > 0.30` (more than 30% of personas have `s < -0.4`).
5. So every persona dot keeps fixed `(x, y)` coordinates on the Canvas map while its color/stance updates as the user clicks different tree nodes.
