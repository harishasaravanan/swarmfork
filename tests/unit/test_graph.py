"""Unit tests for Watts-Strogatz social graph and influencer flags (T1.2)."""

from __future__ import annotations

import numpy as np

from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.personas import generate_personas, load_preset


def test_social_graph_watts_strogatz_and_influencers() -> None:
    """Graph has 500 nodes, mean degree 6, top 5% (25) influencers, and weighted edges."""
    personas = generate_personas(load_preset("tech"), n=500, seed=42)
    graph = build_social_graph(personas, k=6, p=0.1, seed=42)

    assert graph.stats["n"] == 500
    assert graph.stats["mean_degree"] == 6.0
    assert graph.stats["influencer_count"] == 25
    assert sum(1 for p in personas if p["is_influencer"]) == 25

    assert graph.weights.shape == (500,)
    assert graph.neighbors.shape[0] == 500
    assert np.all(graph.weights > 0.0)
    assert len(graph.edges) > 0


def test_social_graph_is_seeded_and_deterministic() -> None:
    """Same personas and seed produce identical edges and influencer flags."""
    p1 = generate_personas(load_preset("campus"), n=500, seed=7)
    p2 = generate_personas(load_preset("campus"), n=500, seed=7)
    g1 = build_social_graph(p1, seed=7)
    g2 = build_social_graph(p2, seed=7)

    assert g1.edges == g2.edges
    assert np.array_equal(g1.weights, g2.weights)
    assert g1.stats == g2.stats


def test_influencer_weights_exceed_non_influencers() -> None:
    """Every flagged influencer has influence >= every non-influencer."""
    personas = generate_personas(load_preset("enterprise"), n=500, seed=99)
    build_social_graph(personas, seed=99)

    inf_scores = [p["traits"]["influence"] for p in personas if p["is_influencer"]]
    non_scores = [p["traits"]["influence"] for p in personas if not p["is_influencer"]]
    assert min(inf_scores) >= max(non_scores)
