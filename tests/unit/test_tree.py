"""Unit and timing tests for breadth-first scenario tree enumerator (T2.2, SAD §7.6)."""

from __future__ import annotations

import time

import pytest

from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.personas import generate_personas, load_preset, personas_to_arrays
from swarmfork.futures.tree import build_tree


@pytest.mark.parametrize(
    ("depth", "expected_total", "expected_leaves"),
    [
        (1, 4, 3),
        (2, 13, 9),
        (3, 40, 27),
    ],
)
def test_build_tree_node_counts_and_leaf_probabilities(
    depth: int,
    expected_total: int,
    expected_leaves: int,
) -> None:
    """Tree builds 1+39 nodes at depth 3 (13 at depth 2, 4 at depth 1) with probs summing to 1."""
    personas = generate_personas(load_preset("tech"), n=500, seed=42)
    graph = build_social_graph(personas, seed=42)
    traits, s0 = personas_to_arrays(personas)

    res = build_tree(
        move_text="Charge Rs 99/month for UPI transfers over Rs 5000",
        s0=s0,
        traits=traits,
        graph=graph,
        depth=depth,
        branching=3,
        seed=42,
    )
    assert len(res.nodes) == expected_total
    leaves = [n for n in res.nodes if n["depth"] == depth]
    assert len(leaves) == expected_leaves
    assert sum(n["path_probability"] for n in leaves) == pytest.approx(1.0, abs=1e-4)
    assert res.degraded is False


def test_build_tree_depth_3_under_3_seconds_with_llm_off() -> None:
    """Full depth-3 tree (1 root + 39 branches = 40 nodes) builds in under 3 seconds."""
    personas = generate_personas(load_preset("campus"), n=500, seed=42)
    graph = build_social_graph(personas, seed=42)
    traits, s0 = personas_to_arrays(personas)

    t0 = time.perf_counter()
    res = build_tree(
        move_text="Charge Rs 99/month for UPI transfers over Rs 5000",
        s0=s0,
        traits=traits,
        graph=graph,
        depth=3,
        branching=3,
        seed=42,
    )
    elapsed = time.perf_counter() - t0
    assert len(res.nodes) == 40
    assert elapsed < 3.0, f"Depth-3 tree took {elapsed:.3f}s (>= 3.0s)"


def test_build_tree_fixed_children_reuses_exact_futures() -> None:
    """Re-running with fixed_children and shock_dampening preserves exact event tree."""
    personas = generate_personas(load_preset("tech"), n=500, seed=42)
    graph = build_social_graph(personas, seed=42)
    traits, s0 = personas_to_arrays(personas)

    orig = build_tree(
        move_text="Raise monthly fee by 25%",
        s0=s0,
        traits=traits,
        graph=graph,
        depth=2,
        branching=3,
        seed=42,
    )
    dampened = build_tree(
        move_text="Raise monthly fee by 25% with student waiver",
        s0=s0,
        traits=traits,
        graph=graph,
        depth=2,
        branching=3,
        seed=42,
        fixed_children=orig.children_by_parent,
        shock_dampening=0.5,
    )
    assert len(orig.nodes) == len(dampened.nodes)
    for n1, n2 in zip(orig.nodes[1:], dampened.nodes[1:]):
        assert n1["event"]["name"] == n2["event"]["name"]
        assert n1["path_probability"] == n2["path_probability"]
