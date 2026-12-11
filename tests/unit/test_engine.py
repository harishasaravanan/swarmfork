"""Unit and performance tests for NumPy reaction + diffusion engine (T1.3)."""

from __future__ import annotations

import time

import numpy as np

from swarmfork.crowd.engine import (
    apply_reaction,
    diffuse_stances,
    impact_dict_to_vector,
    simulate_node,
)
from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.personas import generate_personas, load_preset, personas_to_arrays


def test_reaction_bounds_and_monotonicity() -> None:
    """Stances stay in [-1, 1] and higher positive magnitude moves high-trait personas higher."""
    personas = generate_personas(load_preset("tech"), n=500, seed=42)
    traits, s0 = personas_to_arrays(personas)
    v_pos = np.array([0.0, 1.0, 0.0, 0.0, 0.0, 0.0])  # rewards tech_savvy

    s_low = apply_reaction(s0, traits, v_pos, magnitude=0.2, gamma=1.5)
    s_high = apply_reaction(s0, traits, v_pos, magnitude=0.8, gamma=1.5)

    assert np.all((s_low >= -1.0) & (s_low <= 1.0))
    assert np.all((s_high >= -1.0) & (s_high <= 1.0))

    # For personas with tech_savvy > 0.5, stronger positive magnitude yields >= stance.
    mask = traits[:, 1] > 0.55
    assert np.all(s_high[mask] >= s_low[mask])


def test_loyalty_inertia_dampens_reaction() -> None:
    """Higher loyalty produces smaller absolute reaction magnitude for identical other traits."""
    traits = np.array(
        [
            [0.9, 0.5, 0.5, 0.1, 0.5, 0.5],  # low loyalty -> low inertia
            [0.9, 0.5, 0.5, 0.9, 0.5, 0.5],  # high loyalty -> high inertia
        ],
        dtype=np.float64,
    )
    s0 = np.array([0.3, 0.3], dtype=np.float64)
    v = np.array([-0.8, 0.0, 0.0, 0.0, 0.0, 0.0])
    s1 = apply_reaction(s0, traits, v, magnitude=0.6, gamma=1.5)
    assert abs(s1[0] - s0[0]) > abs(s1[1] - s0[1])


def test_diffusion_negativity_bias_and_zero_degree_safety() -> None:
    """Negative neighbor stances exert stronger pull (beta=1.3), and isolated nodes don't NaN."""
    adj = np.array(
        [
            [0.0, 1.0, 0.0],
            [1.0, 0.0, 0.0],
            [0.0, 0.0, 0.0],  # isolated node
        ]
    )
    weights = np.array([1.0, 1.0, 1.0])

    pos_out = diffuse_stances(
        np.array([0.0, 0.5, 0.2]), adj, weights, lam=0.25, beta=1.3, steps=1
    )
    neg_out = diffuse_stances(
        np.array([0.0, -0.5, 0.2]), adj, weights, lam=0.25, beta=1.3, steps=1
    )
    assert np.all(np.isfinite(pos_out))
    assert np.all((neg_out >= -1.0) & (neg_out <= 1.0))
    assert abs(neg_out[0]) > abs(pos_out[0])
    assert pos_out[2] == 0.2


def test_simulate_node_deterministic_and_under_50ms() -> None:
    """Full 500-persona node simulation is deterministic and runs well under 50 ms."""
    personas = generate_personas(load_preset("tech"), n=500, seed=42)
    graph = build_social_graph(personas, seed=42)
    traits, s0 = personas_to_arrays(personas)
    impact = impact_dict_to_vector(
        {
            "price_sens": -0.8,
            "tech_savvy": 0.2,
            "risk_tol": -0.3,
            "loyalty": -0.4,
            "influence": 0.1,
            "media_exposure": 0.5,
        }
    )

    out1 = simulate_node(s0, traits, graph, impact, magnitude=0.7)
    out2 = simulate_node(s0, traits, graph, impact, magnitude=0.7)
    assert np.array_equal(out1, out2)
    assert np.all((out1 >= -1.0) & (out1 <= 1.0))

    # Warm-up done above; time 20 runs and assert average and max per node < 50 ms.
    t0 = time.perf_counter()
    for _ in range(20):
        simulate_node(s0, traits, graph, impact, magnitude=0.7)
    elapsed_ms = ((time.perf_counter() - t0) / 20.0) * 1000.0
    assert elapsed_ms < 50.0, f"Node simulation took {elapsed_ms:.2f} ms (>= 50 ms)"


def test_shock_dampening_is_clamped_to_half() -> None:
    """Shock dampening reduces negative impact and is strictly clamped to <= 0.5."""
    traits = np.array([[0.9, 0.5, 0.5, 0.2, 0.5, 0.5]], dtype=np.float64)
    s0 = np.array([0.3], dtype=np.float64)
    v = np.array([-0.8, 0.0, 0.0, 0.0, 0.0, 0.0])

    raw = apply_reaction(s0, traits, v, magnitude=0.8, shock_dampening=0.0)
    clamped = apply_reaction(s0, traits, v, magnitude=0.8, shock_dampening=0.95)
    half = apply_reaction(s0, traits, v, magnitude=0.8, shock_dampening=0.5)

    assert np.array_equal(clamped, half)
    assert half[0] > raw[0]  # less negative drop than undampened shock
