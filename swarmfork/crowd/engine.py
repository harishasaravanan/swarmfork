"""Pure NumPy reaction and 2-step social diffusion engine (SAD §7.3)."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from swarmfork.crowd.graph import SocialGraph
from swarmfork.crowd.personas import TRAIT_NAMES


def impact_dict_to_vector(impact: Mapping[str, float]) -> np.ndarray:
    """Convert a 6-trait impact mapping into a clipped NumPy vector in [-1, 1]^6."""
    vec = np.array([float(impact.get(name, 0.0)) for name in TRAIT_NAMES], dtype=np.float64)
    return np.clip(vec, -1.0, 1.0)


def apply_reaction(
    stances: np.ndarray,
    traits: np.ndarray,
    impact: np.ndarray,
    magnitude: float,
    gamma: float = 1.5,
    shock_dampening: float = 0.0,
    mitigation_clamp: float = 0.5,
) -> np.ndarray:
    """Compute direct per-persona reaction and return clipped stances in [-1, 1].

    Formula (SAD §7.3):
        inertia_i = 0.3 + 0.4 * loyalty_i
        Delta_i   = m * tanh(gamma * sum_k v_k * (2 * t_{i,k} - 1)) * (1 - inertia_i)
    Negative reactions are scaled by ``(1 - min(mitigation_clamp, shock_dampening))``.
    """
    m = float(np.clip(magnitude, 0.0, 1.0))
    centered_traits = 2.0 * traits - 1.0  # map [0, 1] -> [-1, 1]
    raw_dot = centered_traits @ impact

    loyalty_idx = TRAIT_NAMES.index("loyalty")
    inertia = 0.3 + 0.4 * traits[:, loyalty_idx]
    delta = m * np.tanh(gamma * raw_dot) * (1.0 - inertia)

    # Clamp mitigation dampening strictly (D-08: at most 50% reduction of negative shocks).
    damp = float(np.clip(shock_dampening, 0.0, min(0.5, mitigation_clamp)))
    if damp > 0.0:
        delta = np.where(delta < 0.0, delta * (1.0 - damp), delta)

    return np.clip(stances + delta, -1.0, 1.0)


def diffuse_stances(
    stances: np.ndarray,
    adj: np.ndarray,
    weights: np.ndarray,
    lam: float = 0.25,
    beta: float = 1.3,
    steps: int = 2,
) -> np.ndarray:
    """Run ``steps`` rounds of influence-weighted neighbor diffusion with negativity bias."""
    s = np.array(stances, dtype=np.float64, copy=True)
    if s.size == 0 or steps <= 0:
        return np.clip(s, -1.0, 1.0)

    denom = adj @ weights
    has_neighbors = denom > 0.0
    safe_denom = np.where(has_neighbors, denom, 1.0)

    for _ in range(steps):
        eff = np.where(s < 0.0, beta * s, s)
        neighbor_avg = (adj @ (weights * eff)) / safe_denom
        updated = (1.0 - lam) * s + lam * neighbor_avg
        s = np.where(has_neighbors, updated, s)
        s = np.clip(s, -1.0, 1.0)
    return s


def simulate_node(
    parent_stances: np.ndarray,
    traits: np.ndarray,
    graph: SocialGraph,
    impact: np.ndarray,
    magnitude: float,
    *,
    gamma: float = 1.5,
    lam: float = 0.25,
    beta: float = 1.3,
    diffusion_steps: int = 2,
    shock_dampening: float = 0.0,
    mitigation_clamp: float = 0.5,
) -> np.ndarray:
    """Simulate one tree node: direct reaction followed by social diffusion."""
    reacted = apply_reaction(
        parent_stances,
        traits,
        impact,
        magnitude,
        gamma=gamma,
        shock_dampening=shock_dampening,
        mitigation_clamp=mitigation_clamp,
    )
    return diffuse_stances(
        reacted,
        graph.adj,
        graph.weights,
        lam=lam,
        beta=beta,
        steps=diffusion_steps,
    )
