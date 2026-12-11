# SwarmFork Math Reference (SAD §7.3 & §7.7)

All parameters below are documented modeling assumptions stored in `config.yaml` (`gamma = 1.5`, `lambda = 0.25`, `beta = 1.3`, `diffusion_steps = 2`, `approval_threshold = 0.2`, `churn_threshold = -0.4`, `disaster_churn = 0.30`, `churn_weight = 1.5`, `mitigation_clamp = 0.5`).

## 1. Reaction & Inertia
```text
inertia_i = 0.3 + 0.4 * loyalty_i
Delta_i   = m * tanh( gamma * sum_k v_k * (2 * t_{i,k} - 1) ) * (1 - inertia_i)
s_i       <- clip( s_i + Delta_i, -1, 1 )
```
- **Intuition:** Traits are mapped from `[0, 1]` to `[-1, +1]`, dotted with the event impact `v`, squashed with `tanh` so extreme values saturate smoothly, scaled by event magnitude `m`, and damped by loyalty-driven inertia.
- **Verified numeric example** (`gamma = 1.5`, `m = 0.6`, `v = [-0.8, 0, 0, -0.4, 0, 0]`):
  - **Persona A** (`price_sens = 0.9`, `loyalty = 0.8`, `s0 = 0.30`):
    - `dot = (-0.8)*(0.8) + (-0.4)*(0.6) = -0.8800`
    - `inertia = 0.3 + 0.4 * 0.8 = 0.6200`
    - `Delta = 0.6 * tanh(1.5 * -0.8800) * (1 - 0.6200) = -0.1976`
    - `s1 = clip(0.30 - 0.1976, -1, 1) = 0.1024`
  - **Persona B** (`price_sens = 0.2`, `loyalty = 0.2`, `s0 = 0.40`):
    - `dot = (-0.8)*(-0.6) + (-0.4)*(-0.6) = +0.7200`
    - `inertia = 0.3 + 0.4 * 0.2 = 0.3800`
    - `Delta = 0.6 * tanh(1.5 * 0.7200) * (1 - 0.3800) = +0.2951`
    - `s1 = clip(0.40 + 0.2951, -1, 1) = 0.6951`

## 2. Social Diffusion (2 steps)
```text
s_i <- (1 - lambda) * s_i + lambda * ( sum_j A_{ij} * w_j * eff(s_j) ) / ( sum_j A_{ij} * w_j )
where eff(s_j) = beta * s_j  if s_j < 0  else  s_j
```
- **Intuition:** Each person blends `75%` of their own stance with `25%` of their neighbors' influence-weighted average, where negative neighbor stances hit `1.3x` harder (`beta = 1.3`, negativity bias), clipped to `[-1, 1]`.

## 3. Node Metrics
```text
approval     = mean(s > 0.2)
churn        = mean(s < -0.4)
polarization = std(s)
value_R      = approval - 1.5 * churn
disaster     = (churn > 0.30)
```
- **Intuition:** Churn hurts `1.5x` as much as approval helps (`churn_weight = 1.5`), and losing more than `30%` of the crowd marks the branch as a disaster.

## 4. Plan Metrics Across Tree Leaves
```text
path_probability(leaf) = prod_{e in path} prob(e)
expected_value         = sum_{leaf} path_probability(leaf) * R(leaf)
worst_case             = min_{leaf} R(leaf)
p_disaster             = sum_{leaf: disaster(leaf)} path_probability(leaf)
```
- **Intuition:** Expected value averages across all enumerated futures weighted by branch probability, while `worst_case` and `p_disaster` surface tail risk.
