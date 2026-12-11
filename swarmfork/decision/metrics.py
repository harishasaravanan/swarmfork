"""Plan-level scenario tree aggregation and objection summaries (SAD §7.7)."""

from __future__ import annotations

from collections import Counter
from typing import Any

from swarmfork.crowd.personas import TRAIT_LABELS, TRAIT_NAMES


def persona_reason(
    persona: dict[str, Any],
    stance: float,
    event: dict[str, Any] | None = None,
) -> str:
    """Generate a deterministic template explanation for a persona's stance."""
    traits = persona.get("traits") or {}
    ranked = sorted(
        ((t, float(traits.get(t, 0.5))) for t in TRAIT_NAMES),
        key=lambda kv: (-kv[1], kv[0]),
    )
    top_trait_key = ranked[0][0]
    top_trait = TRAIT_LABELS.get(top_trait_key, top_trait_key)
    seg = str(persona.get("segment", "user")).replace("_", " ")
    ev_clause = f" after '{event['name']}'" if event and event.get("name") else ""

    if stance < -0.4:
        return (
            f"Churns / opposes ({stance:+.2f}): {seg} driven by high {top_trait}{ev_clause}."
        )
    if stance > 0.2:
        return (
            f"Supports / approves ({stance:+.2f}): {seg} reassured by {top_trait}{ev_clause}."
        )
    return f"Undecided / neutral ({stance:+.2f}): {seg} weighing {top_trait}{ev_clause}."


def _trace_path(node_id: str, by_id: dict[str, dict[str, Any]]) -> list[str]:
    path: list[str] = []
    cur: str | None = node_id
    seen: set[str] = set()
    while cur is not None and cur in by_id and cur not in seen:
        seen.add(cur)
        path.append(cur)
        cur = by_id[cur].get("parent_id")
    path.reverse()
    return path


def collect_objections(
    leaf_nodes: list[dict[str, Any]],
    personas: list[dict[str, Any]],
    *,
    churn_threshold: float = -0.4,
) -> list[dict[str, Any]]:
    """Summarize churning personas by segment, dominant trait, and sample template reason."""
    if not leaf_nodes or not personas:
        return []

    seg_counts: Counter[str] = Counter()
    trait_sums: dict[str, dict[str, float]] = {}
    sample_reasons: dict[str, str] = {}

    for leaf in leaf_nodes:
        state = leaf.get("state") or []
        ev = leaf.get("event")
        for idx, stance in enumerate(state):
            if idx >= len(personas):
                break
            if float(stance) < churn_threshold:
                persona = personas[idx]
                seg = str(persona.get("segment", "general"))
                seg_counts[seg] += 1
                if seg not in trait_sums:
                    trait_sums[seg] = {t: 0.0 for t in TRAIT_NAMES}
                for t in TRAIT_NAMES:
                    trait_sums[seg][t] += float(persona["traits"].get(t, 0.5))
                if seg not in sample_reasons:
                    sample_reasons[seg] = persona_reason(persona, float(stance), ev)

    objections: list[dict[str, Any]] = []
    for seg, count in seg_counts.most_common():
        avg_traits = {t: round(trait_sums[seg][t] / count, 4) for t in TRAIT_NAMES}
        top_trait = max(avg_traits.items(), key=lambda kv: kv[1])[0]
        objections.append(
            {
                "segment": seg,
                "count": count,
                "top_trait": top_trait,
                "avg_traits": avg_traits,
                "sample_reason": sample_reasons[seg],
            }
        )
    return objections


def compute_plan_metrics(
    nodes: list[dict[str, Any]],
    personas: list[dict[str, Any]],
    *,
    churn_threshold: float = -0.4,
) -> dict[str, Any]:
    """Aggregate leaf outcomes into expected_value, worst_case, p_disaster, top_objections."""
    if not nodes:
        return {
            "expected_value": 0.0,
            "worst_case": 0.0,
            "worst_path": [],
            "p_disaster": 0.0,
            "top_objections": [],
        }

    by_id = {n["id"]: n for n in nodes}
    parent_ids = {n["parent_id"] for n in nodes if n.get("parent_id") is not None}
    leaves = [n for n in nodes if n["id"] not in parent_ids]
    if not leaves:
        leaves = [nodes[-1]]

    prob_sum = sum(float(leaf.get("path_probability", 0.0)) for leaf in leaves)
    if prob_sum > 0.0:
        expected_value = sum(
            (float(leaf["path_probability"]) / prob_sum) * float(leaf["metrics"]["value_r"])
            for leaf in leaves
        )
        p_disaster = sum(
            float(leaf["path_probability"])
            for leaf in leaves
            if bool(leaf["metrics"].get("disaster", False))
        )
    else:
        expected_value = sum(float(leaf["metrics"]["value_r"]) for leaf in leaves) / len(leaves)
        p_disaster = sum(
            1.0 for leaf in leaves if bool(leaf["metrics"].get("disaster", False))
        ) / len(leaves)

    worst_leaf = min(leaves, key=lambda n: float(n["metrics"]["value_r"]))
    worst_case = float(worst_leaf["metrics"]["value_r"])
    worst_path = _trace_path(worst_leaf["id"], by_id)
    top_objections = collect_objections([worst_leaf], personas, churn_threshold=churn_threshold)

    return {
        "expected_value": round(expected_value, 6),
        "worst_case": round(worst_case, 6),
        "worst_path": worst_path,
        "p_disaster": round(min(1.0, max(0.0, p_disaster)), 6),
        "top_objections": top_objections,
    }
