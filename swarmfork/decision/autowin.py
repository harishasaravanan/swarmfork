"""Auto-Win clamped plan mitigation rewriter and same-futures evaluator (SAD §7.8, D-08)."""

from __future__ import annotations

import copy
import json
import re
from typing import Any

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.personas import TRAIT_NAMES, personas_to_arrays
from swarmfork.decision.metrics import collect_objections, compute_plan_metrics
from swarmfork.futures.events import ImpactSchema
from swarmfork.futures.templates import score_launch_move
from swarmfork.futures.tree import build_tree
from swarmfork.llm.adapter import LLMAdapter


class LaunchImpactSchema(BaseModel):
    """Schema for Auto-Win launch impact override."""

    model_config = ConfigDict(extra="forbid")

    magnitude: float = Field(ge=0.0, le=1.0)
    impact: ImpactSchema


class AutoWinSchema(BaseModel):
    """Pydantic schema matching ``contracts/autowin.schema.json`` (before clamp)."""

    model_config = ConfigDict(extra="forbid")

    revised_plan_text: str = Field(min_length=1)
    launch_impact: LaunchImpactSchema
    shock_dampening: float = Field(ge=0.0)
    rationale: str = Field(min_length=1)


MITIGATION_TEMPLATES: dict[str, dict[str, Any]] = {
    "student_exemption": {
        "revised_plan_suffix": "with a free tier and verified student exemption",
        "shock_dampening": 0.40,
        "impact_shift": {
            "price_sens": 0.45,
            "tech_savvy": 0.15,
            "risk_tol": 0.10,
            "loyalty": 0.25,
            "influence": 0.20,
            "media_exposure": 0.20,
        },
        "rationale": (
            "Free threshold + student exemption directly relieves high price_sens churners."
        ),
    },
    "grandfathering": {
        "revised_plan_suffix": "with 12-month grandfathering for existing loyal members",
        "shock_dampening": 0.35,
        "impact_shift": {
            "price_sens": 0.25,
            "tech_savvy": 0.05,
            "risk_tol": 0.15,
            "loyalty": 0.55,
            "influence": 0.15,
            "media_exposure": 0.20,
        },
        "rationale": "Grandfathering protects loyal cohorts and reduces switching incentives.",
    },
    "proactive_messaging": {
        "revised_plan_suffix": "paired with proactive savings calculator and 30-day opt-out",
        "shock_dampening": 0.30,
        "impact_shift": {
            "price_sens": 0.20,
            "tech_savvy": 0.10,
            "risk_tol": 0.35,
            "loyalty": 0.20,
            "influence": 0.20,
            "media_exposure": 0.40,
        },
        "rationale": "Clear framing and opt-out notice blunt rumor/media amplification.",
    },
}


def clamp_autowin_proposal(
    proposal: dict[str, Any],
    *,
    mitigation_clamp: float = 0.5,
) -> dict[str, Any]:
    """Validate an Auto-Win proposal and strictly clamp ``shock_dampening <= 0.5``."""
    model = AutoWinSchema.model_validate(proposal)
    data = model.model_dump()
    max_damp = min(0.5, max(0.0, float(mitigation_clamp)))
    data["shock_dampening"] = round(float(np.clip(data["shock_dampening"], 0.0, max_damp)), 4)
    data["launch_impact"]["magnitude"] = round(
        float(np.clip(data["launch_impact"]["magnitude"], 0.05, 0.9)),
        4,
    )
    return data


def _select_template_mitigation(
    move: str,
    objections: list[dict[str, Any]],
    mitigation_clamp: float,
) -> dict[str, Any]:
    """Select one of the 3 hand-written mitigation templates based on top objections."""
    top_seg = objections[0]["segment"] if objections else ""
    top_trait = objections[0]["top_trait"] if objections else "price_sens"

    if "student" in top_seg or "campus" in top_seg or top_trait == "price_sens":
        tpl = MITIGATION_TEMPLATES["student_exemption"]
    elif top_trait == "loyalty":
        tpl = MITIGATION_TEMPLATES["grandfathering"]
    else:
        tpl = MITIGATION_TEMPLATES["proactive_messaging"]

    base_launch = score_launch_move(move)
    shifted = {
        t: round(
            float(np.clip(base_launch["impact"][t] + tpl["impact_shift"][t], -1.0, 1.0)),
            4,
        )
        for t in TRAIT_NAMES
    }
    raw = {
        "revised_plan_text": f"{move.strip()} ({tpl['revised_plan_suffix']})",
        "launch_impact": {
            "magnitude": round(max(0.1, float(base_launch["magnitude"]) * 0.85), 4),
            "impact": shifted,
        },
        "shock_dampening": tpl["shock_dampening"],
        "rationale": tpl["rationale"],
    }
    return clamp_autowin_proposal(raw, mitigation_clamp=mitigation_clamp)


def _strip_fence(text: str) -> str:
    cleaned = text.strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    return m.group(1) if m else cleaned


def apply_autowin(
    bundle: dict[str, Any],
    *,
    adapter: LLMAdapter | None = None,
) -> dict[str, Any]:
    """Generate a clamped Auto-Win plan variant and re-simulate over the same futures."""
    out = copy.deepcopy(bundle)
    cfg = out.get("config") or {}
    personas = out.get("personas") or []
    nodes = out.get("nodes") or []
    move = str(out.get("move") or "Proposed move")
    mitigation_clamp = float(cfg.get("mitigation_clamp", 0.5))

    # Collect objections from the 3 worst leaves (SAD §7.8 step 1).
    parent_ids = {n["parent_id"] for n in nodes if n.get("parent_id") is not None}
    leaves = [n for n in nodes if n["id"] not in parent_ids] or nodes[-1:]
    worst_3 = sorted(leaves, key=lambda n: float(n["metrics"]["value_r"]))[:3]
    objections = collect_objections(
        worst_3,
        personas,
        churn_threshold=float(cfg.get("churn_threshold", -0.4)),
    )

    aw_mode = "scripted"
    aw_degraded = False
    aw_reason: str | None = None
    proposal: dict[str, Any] | None = None

    if adapter is not None and adapter.mode != "off":
        prompt = (
            f"Move: {move}\nTop objections: {json.dumps(objections[:3])}\n"
            "Return JSON matching autowin.schema.json with shock_dampening <= 0.5."
        )
        res = adapter.complete(prompt, system="SwarmFork Auto-Win", schema_name="autowin")
        if res.text is not None:
            try:
                parsed = json.loads(_strip_fence(res.text))
                proposal = clamp_autowin_proposal(parsed, mitigation_clamp=mitigation_clamp)
                aw_mode = res.mode
            except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
                aw_degraded = True
                aw_reason = f"autowin_fallback:{type(exc).__name__}"
        else:
            aw_degraded = True
            aw_reason = res.reason or "autowin_llm_empty"

    if proposal is None:
        proposal = _select_template_mitigation(move, objections, mitigation_clamp)

    # Extract exact child events per parent from the original tree (SAD §7.8 step 4).
    fixed_children: dict[str, list[dict[str, Any]]] = {}
    for node in nodes[1:]:
        pid = node.get("parent_id")
        if pid is not None and node.get("event"):
            fixed_children.setdefault(pid, []).append(node["event"])

    seed = int(cfg.get("seed", 42))
    graph = build_social_graph(personas, k=6, p=0.1, seed=seed)
    traits, s0 = personas_to_arrays(personas)
    max_depth = max((int(n.get("depth", 0)) for n in nodes), default=1)

    launch_event = {
        "name": proposal["revised_plan_text"][:60],
        "type": "internal",
        "description": proposal["revised_plan_text"][:240],
        "probability": 1.0,
        "magnitude": proposal["launch_impact"]["magnitude"],
        "impact": proposal["launch_impact"]["impact"],
    }

    aw_tree = build_tree(
        proposal["revised_plan_text"],
        s0,
        traits,
        graph,
        depth=max(1, max_depth),
        branching=int(cfg.get("branching", 3)),
        seed=seed,
        gamma=float(cfg.get("gamma", 1.5)),
        lam=float(cfg.get("lambda", 0.25)),
        beta=float(cfg.get("beta", 1.3)),
        diffusion_steps=int(cfg.get("diffusion_steps", 2)),
        approval_threshold=float(cfg.get("approval_threshold", 0.2)),
        churn_threshold=float(cfg.get("churn_threshold", -0.4)),
        disaster_churn=float(cfg.get("disaster_churn", 0.30)),
        churn_weight=float(cfg.get("churn_weight", 1.5)),
        shock_dampening=float(proposal["shock_dampening"]),
        mitigation_clamp=mitigation_clamp,
        launch_event=launch_event,
        fixed_children=fixed_children,
        mode=aw_mode,
    )

    aw_metrics = compute_plan_metrics(
        aw_tree.nodes,
        personas,
        churn_threshold=float(cfg.get("churn_threshold", -0.4)),
    )
    orig_pm = out.get("plan_metrics") or {}
    delta = {
        "expected_value": round(
            aw_metrics["expected_value"] - float(orig_pm.get("expected_value", 0.0)), 6
        ),
        "worst_case": round(
            aw_metrics["worst_case"] - float(orig_pm.get("worst_case", 0.0)), 6
        ),
        "p_disaster": round(
            aw_metrics["p_disaster"] - float(orig_pm.get("p_disaster", 0.0)), 6
        ),
    }

    out["autowin"] = {
        **proposal,
        "mode": aw_mode,
        "degraded": aw_degraded,
        "degraded_reason": aw_reason,
        "nodes": aw_tree.nodes,
        "plan_metrics": aw_metrics,
        "delta": delta,
        "note": "mitigation effects are estimates; see sensitivity band",
    }
    return out
