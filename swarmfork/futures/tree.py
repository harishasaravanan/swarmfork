"""Breadth-first scenario tree enumerator (SAD §7.6)."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from swarmfork.crowd.engine import apply_reaction, impact_dict_to_vector, simulate_node
from swarmfork.crowd.graph import SocialGraph
from swarmfork.crowd.metrics import compute_node_metrics
from swarmfork.futures.templates import (
    normalize_sibling_events,
    score_launch_move,
    select_template_events,
)

EventGenFn = Callable[
    [str, list[dict[str, Any]], int, int],
    tuple[list[dict[str, Any]], bool, str | None],
]


@dataclass
class TreeResult:
    """Complete enumerated scenario tree and per-parent event choices."""

    nodes: list[dict[str, Any]]
    children_by_parent: dict[str, list[dict[str, Any]]]
    mode: str
    degraded: bool = False
    degraded_reasons: list[str] = field(default_factory=list)


def _quantize_state(state: np.ndarray) -> list[float]:
    """Store 500-float crowd stance compactly at float16 precision within [-1, 1]."""
    q = np.clip(state.astype(np.float16).astype(np.float64), -1.0, 1.0)
    return [round(float(x), 4) for x in q]


def _default_event_fn(
    move_text: str,
    path_events: list[dict[str, Any]],
    branching: int,
    node_seed: int,
) -> tuple[list[dict[str, Any]], bool, str | None]:
    used = {ev["name"] for ev in path_events}
    events = select_template_events(
        move_text,
        used_names=used,
        k=branching,
        seed=node_seed,
    )
    return events, False, None


def _simulate_with_fallback(
    parent_stances: np.ndarray,
    traits: np.ndarray,
    graph: SocialGraph,
    event: dict[str, Any],
    *,
    gamma: float,
    lam: float,
    beta: float,
    diffusion_steps: int,
    shock_dampening: float,
    mitigation_clamp: float,
) -> tuple[np.ndarray, bool, str | None]:
    """Run node simulation with SAD §4.4 fallback (no-diffusion reaction if graph fails)."""
    impact = impact_dict_to_vector(event["impact"])
    magnitude = float(event["magnitude"])
    try:
        state = simulate_node(
            parent_stances,
            traits,
            graph,
            impact,
            magnitude,
            gamma=gamma,
            lam=lam,
            beta=beta,
            diffusion_steps=diffusion_steps,
            shock_dampening=shock_dampening,
            mitigation_clamp=mitigation_clamp,
        )
        return state, False, None
    except Exception as exc:
        try:
            state = apply_reaction(
                parent_stances,
                traits,
                impact,
                magnitude,
                gamma=gamma,
                shock_dampening=shock_dampening,
                mitigation_clamp=mitigation_clamp,
            )
            return state, True, f"diffusion_fallback:{type(exc).__name__}"
        except Exception as exc2:
            return (
                np.array(parent_stances, dtype=np.float64, copy=True),
                True,
                f"node_state_fallback:{type(exc2).__name__}",
            )


def build_tree(
    move_text: str,
    s0: np.ndarray,
    traits: np.ndarray,
    graph: SocialGraph,
    *,
    depth: int = 3,
    branching: int = 3,
    seed: int = 42,
    gamma: float = 1.5,
    lam: float = 0.25,
    beta: float = 1.3,
    diffusion_steps: int = 2,
    approval_threshold: float = 0.2,
    churn_threshold: float = -0.4,
    disaster_churn: float = 0.30,
    churn_weight: float = 1.5,
    shock_dampening: float = 0.0,
    mitigation_clamp: float = 0.5,
    launch_event: dict[str, Any] | None = None,
    fixed_children: dict[str, list[dict[str, Any]]] | None = None,
    event_fn: EventGenFn | None = None,
    mode: str = "template",
    on_node: Callable[[dict[str, Any]], None] | None = None,
) -> TreeResult:
    """Enumerate all futures breadth-first up to ``depth`` levels."""
    max_depth = max(1, min(3, int(depth)))
    k = max(1, int(branching))
    gen_fn = event_fn or _default_event_fn
    root_event = launch_event or score_launch_move(move_text)

    degraded = False
    reasons: list[str] = []

    root_state, node_deg, node_reason = _simulate_with_fallback(
        s0,
        traits,
        graph,
        root_event,
        gamma=gamma,
        lam=lam,
        beta=beta,
        diffusion_steps=diffusion_steps,
        shock_dampening=shock_dampening,
        mitigation_clamp=mitigation_clamp,
    )
    if node_deg and node_reason:
        degraded = True
        reasons.append(node_reason)

    root_metrics = compute_node_metrics(
        root_state,
        approval_threshold=approval_threshold,
        churn_threshold=churn_threshold,
        disaster_churn=disaster_churn,
        churn_weight=churn_weight,
    )
    root_node: dict[str, Any] = {
        "id": "n0",
        "parent_id": None,
        "depth": 0,
        "event": root_event,
        "path_probability": 1.0,
        "metrics": root_metrics,
        "state": _quantize_state(root_state),
    }
    if on_node is not None:
        on_node(root_node)

    nodes: list[dict[str, Any]] = [root_node]
    children_by_parent: dict[str, list[dict[str, Any]]] = {}

    # BFS queue entries: (node_id, depth, state_float64, path_prob, path_events)
    queue: deque[tuple[str, int, np.ndarray, float, list[dict[str, Any]]]] = deque()
    queue.append(("n0", 0, root_state, 1.0, [root_event]))
    counter = 1

    while queue:
        parent_id, cur_depth, parent_state, parent_prob, path_events = queue.popleft()
        if cur_depth >= max_depth:
            continue

        if fixed_children is not None and parent_id in fixed_children:
            child_events = normalize_sibling_events(fixed_children[parent_id][:k])
        else:
            node_seed = seed + counter * 31
            child_events, ev_deg, ev_reason = gen_fn(move_text, path_events, k, node_seed)
            if ev_deg and ev_reason:
                degraded = True
                reasons.append(ev_reason)
            child_events = normalize_sibling_events(child_events[:k])

        children_by_parent[parent_id] = child_events

        for ev in child_events:
            child_id = f"n{counter}"
            counter += 1
            child_prob = round(float(parent_prob * float(ev["probability"])), 8)
            child_state, c_deg, c_reason = _simulate_with_fallback(
                parent_state,
                traits,
                graph,
                ev,
                gamma=gamma,
                lam=lam,
                beta=beta,
                diffusion_steps=diffusion_steps,
                shock_dampening=shock_dampening,
                mitigation_clamp=mitigation_clamp,
            )
            if c_deg and c_reason:
                degraded = True
                reasons.append(c_reason)

            c_metrics = compute_node_metrics(
                child_state,
                approval_threshold=approval_threshold,
                churn_threshold=churn_threshold,
                disaster_churn=disaster_churn,
                churn_weight=churn_weight,
            )
            child_node: dict[str, Any] = {
                "id": child_id,
                "parent_id": parent_id,
                "depth": cur_depth + 1,
                "event": ev,
                "path_probability": child_prob,
                "metrics": c_metrics,
                "state": _quantize_state(child_state),
            }
            nodes.append(child_node)
            if on_node is not None:
                on_node(child_node)

            queue.append(
                (child_id, cur_depth + 1, child_state, child_prob, [*path_events, ev])
            )

    return TreeResult(
        nodes=nodes,
        children_by_parent=children_by_parent,
        mode=mode,
        degraded=degraded,
        degraded_reasons=sorted(set(reasons)),
    )
