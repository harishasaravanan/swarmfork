"""Watts-Strogatz small-world social graph and influencer flags (SAD §7.2)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import networkx as nx
import numpy as np


@dataclass
class SocialGraph:
    """Weighted social graph prepared for fast vectorized NumPy diffusion."""

    n: int
    adj: np.ndarray
    weights: np.ndarray
    neighbors: np.ndarray
    edges: list[list[float]]
    stats: dict[str, Any]


def _ring_lattice_fallback(n: int, k: int) -> list[tuple[int, int]]:
    """Fallback k-regular ring lattice if NetworkX graph construction fails."""
    half_k = max(1, k // 2)
    edge_list: list[tuple[int, int]] = []
    for u in range(n):
        for offset in range(1, half_k + 1):
            v = (u + offset) % n
            if u < v:
                edge_list.append((u, v))
            elif v < u:
                edge_list.append((v, u))
    return sorted(set(edge_list))


def build_social_graph(
    personas: list[dict[str, Any]],
    k: int = 6,
    p: float = 0.1,
    seed: int = 42,
    influencer_frac: float = 0.05,
) -> SocialGraph:
    """Build a seeded Watts-Strogatz graph and flag the top 5% influencers.

    Mutates ``personas[i]["is_influencer"]`` in place to match the top
    ``influencer_frac`` of personas ranked by ``traits["influence"]``.
    """
    n = len(personas)
    if n == 0:
        return SocialGraph(
            n=0,
            adj=np.zeros((0, 0), dtype=np.float64),
            weights=np.zeros(0, dtype=np.float64),
            neighbors=np.zeros((0, 0), dtype=np.float64),
            edges=[],
            stats={"n": 0, "edge_count": 0, "mean_degree": 0.0, "influencer_count": 0},
        )

    eff_k = min(k, max(2, n - 1))
    if eff_k % 2 == 1:
        eff_k = max(2, eff_k - 1)

    try:
        gx = nx.watts_strogatz_graph(n=n, k=eff_k, p=p, seed=seed)
        raw_edges = sorted((min(u, v), max(u, v)) for u, v in gx.edges())
        clustering = float(nx.average_clustering(gx))
    except Exception:
        raw_edges = _ring_lattice_fallback(n, eff_k)
        clustering = 0.0

    # Flag top 5% by influence trait (tie-broken by smaller index for determinism).
    inf_count = max(1, round(n * influencer_frac))
    ranked_ids = sorted(
        range(n),
        key=lambda i: (-float(personas[i]["traits"]["influence"]), i),
    )
    influencer_set = set(ranked_ids[:inf_count])
    for i, persona in enumerate(personas):
        persona["is_influencer"] = i in influencer_set

    # Source influence weight with small positive floor so denominator is never zero.
    weights = np.array(
        [max(0.05, float(personas[i]["traits"]["influence"])) for i in range(n)],
        dtype=np.float64,
    )

    adj = np.zeros((n, n), dtype=np.float64)
    edges_out: list[list[float]] = []
    for u, v in raw_edges:
        adj[u, v] = 1.0
        adj[v, u] = 1.0
        edge_w = round(float(0.5 * (weights[u] + weights[v])), 4)
        edges_out.append([int(u), int(v), edge_w])

    degrees = adj.sum(axis=1)
    stats = {
        "n": n,
        "edge_count": len(edges_out),
        "min_degree": int(degrees.min()),
        "mean_degree": round(float(degrees.mean()), 4),
        "max_degree": int(degrees.max()),
        "clustering": round(clustering, 4),
        "influencer_count": len(influencer_set),
    }

    return SocialGraph(
        n=n,
        adj=adj,
        weights=weights,
        neighbors=adj,
        edges=edges_out,
        stats=stats,
    )
