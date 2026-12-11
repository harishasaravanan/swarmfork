"""Pre-registered historical backtest harness (SAD §7.9, T4.2-T4.3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from swarmfork.crowd.engine import apply_reaction, impact_dict_to_vector
from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.layout import assign_pca_layout
from swarmfork.crowd.metrics import compute_node_metrics
from swarmfork.crowd.personas import generate_personas, load_preset, personas_to_arrays
from swarmfork.decision.metrics import compute_plan_metrics
from swarmfork.futures.tree import build_tree
from swarmfork.orchestrator.bundle import ROOT, load_config

CASES_DIR = ROOT / "data" / "cases"
BASELINES_DIR = ROOT / "data" / "baselines"
RESULTS_DIR = ROOT / "results"


def load_case(case_id: str, cases_dir: Path | None = None) -> dict[str, Any]:
    """Load an anonymized backtest case brief and pre-registered launch vector."""
    base = cases_dir or CASES_DIR
    return json.loads((base / f"{case_id}.json").read_text(encoding="utf-8"))


def read_manual_baseline(case_id: str, baselines_dir: Path | None = None) -> dict[str, Any]:
    """Read the manual single-shot LLM baseline file; returns 'not run' if answer is null."""
    base = baselines_dir or BASELINES_DIR
    path = base / f"{case_id}.json"
    if not path.is_file():
        return {
            "case_id": case_id,
            "mode": "manual",
            "status": "not run",
            "predicted_direction": None,
        }
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("answer") is None:
        return {
            "case_id": case_id,
            "mode": "manual",
            "status": "not run",
            "predicted_direction": None,
        }
    return {
        "case_id": case_id,
        "mode": "manual",
        "status": "filled",
        "predicted_direction": data.get("predicted_direction") or "neutral",
    }


def _direction_label(delta_val: float) -> str:
    if delta_val > 1e-9:
        return "positive"
    if delta_val < -1e-9:
        return "negative"
    return "neutral"


def _net_loyalty(metrics: dict[str, Any]) -> float:
    return float(metrics["approval"]) - float(metrics["churn"])


def score_case_flat_crowd(
    case: dict[str, Any],
    *,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Baseline: depth-1 flat crowd reaction with zero diffusion (CrowdPulse ablation)."""
    c = cfg or load_config()
    seed = int(c["seed"])
    preset = load_preset(str(case.get("preset", "tech")))
    personas = generate_personas(preset, n=int(c["personas"]), seed=seed)
    traits, s0 = personas_to_arrays(personas)

    m0 = compute_node_metrics(
        s0,
        approval_threshold=float(c["approval_threshold"]),
        churn_threshold=float(c["churn_threshold"]),
        disaster_churn=float(c["disaster_churn"]),
        churn_weight=float(c["churn_weight"]),
    )
    launch = case["launch_event"]
    v = impact_dict_to_vector(launch["impact"])
    s1 = apply_reaction(
        s0,
        traits,
        v,
        magnitude=float(launch["magnitude"]),
        gamma=float(c["gamma"]),
    )
    m1 = compute_node_metrics(
        s1,
        approval_threshold=float(c["approval_threshold"]),
        churn_threshold=float(c["churn_threshold"]),
        disaster_churn=float(c["disaster_churn"]),
        churn_weight=float(c["churn_weight"]),
    )

    delta_nl = round(_net_loyalty(m1) - _net_loyalty(m0), 6)
    return {
        "case_id": case["case_id"],
        "system": "flat_crowd",
        "mode": "template",
        "delta_net_loyalty": delta_nl,
        "predicted_direction": _direction_label(delta_nl),
        "approval": m1["approval"],
        "churn": m1["churn"],
    }


def score_case_full_swarmfork(
    case: dict[str, Any],
    *,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run full depth-3 SwarmFork simulation on a pre-registered case brief."""
    c = cfg or load_config()
    seed = int(c["seed"])
    preset = load_preset(str(case.get("preset", "tech")))
    personas = generate_personas(preset, n=int(c["personas"]), seed=seed)
    graph = build_social_graph(personas, k=6, p=0.1, seed=seed)
    assign_pca_layout(personas, seed=seed)
    traits, s0 = personas_to_arrays(personas)

    m0 = compute_node_metrics(
        s0,
        approval_threshold=float(c["approval_threshold"]),
        churn_threshold=float(c["churn_threshold"]),
        disaster_churn=float(c["disaster_churn"]),
        churn_weight=float(c["churn_weight"]),
    )
    base_nl = _net_loyalty(m0)

    tree = build_tree(
        str(case["brief"]),
        s0,
        traits,
        graph,
        depth=int(c["depth"]),
        branching=int(c["branching"]),
        seed=seed,
        gamma=float(c["gamma"]),
        lam=float(c["lambda"]),
        beta=float(c["beta"]),
        diffusion_steps=int(c["diffusion_steps"]),
        approval_threshold=float(c["approval_threshold"]),
        churn_threshold=float(c["churn_threshold"]),
        disaster_churn=float(c["disaster_churn"]),
        churn_weight=float(c["churn_weight"]),
        mitigation_clamp=float(c["mitigation_clamp"]),
        launch_event=case["launch_event"],
        mode="template",
    )
    pm = compute_plan_metrics(
        tree.nodes,
        personas,
        churn_threshold=float(c["churn_threshold"]),
    )

    max_depth = max(int(n["depth"]) for n in tree.nodes)
    leaves = [n for n in tree.nodes if n["depth"] == max_depth]
    leaf_deltas = [_net_loyalty(leaf["metrics"]) - base_nl for leaf in leaves]
    median_delta = round(float(np.median(leaf_deltas)), 6)

    by_id = {n["id"]: n for n in tree.nodes}
    worst_path_names = [by_id[nid]["event"]["name"] for nid in pm["worst_path"] if nid in by_id]

    return {
        "case_id": case["case_id"],
        "system": "full_swarmfork",
        "mode": "template",
        "median_delta_net_loyalty": median_delta,
        "predicted_direction": _direction_label(median_delta),
        "expected_value": pm["expected_value"],
        "worst_case": pm["worst_case"],
        "p_disaster": pm["p_disaster"],
        "worst_branch": " -> ".join(worst_path_names),
    }


def run_backtest(
    case_ids: list[str] | None = None,
    *,
    out_md: Path | None = None,
    out_json: Path | None = None,
) -> dict[str, Any]:
    """Score all backtest cases once with frozen config and write results/backtest.md."""
    ids = case_ids or ["B1", "B2", "B3"]
    cfg = load_config()
    rows: list[dict[str, Any]] = []

    for cid in ids:
        case = load_case(cid)
        manual = read_manual_baseline(cid)
        flat = score_case_flat_crowd(case, cfg=cfg)
        full = score_case_full_swarmfork(case, cfg=cfg)
        rows.append(
            {
                "case_id": cid,
                "role": case.get("role", "test"),
                "verified": bool(case.get("verified", False)),
                "known_direction": case["known_direction"],
                "single_shot": manual,
                "flat_crowd": flat,
                "full_swarmfork": full,
            }
        )

    full_hits = sum(
        1 for r in rows if r["full_swarmfork"]["predicted_direction"] == r["known_direction"]
    )
    flat_hits = sum(
        1 for r in rows if r["flat_crowd"]["predicted_direction"] == r["known_direction"]
    )

    md_lines = [
        "# Backtest Results (Frozen Config `S-freeze`, SAD §7.9)",
        "",
        "- **Mode:** `template` (LLM off; single-shot baseline `manual`)",
        "- **Pre-registration commit:** `b9c69c0f8846939d105bad9d2d992d264482f445`",
        f"- **Directional consistency (Full SwarmFork):** {full_hits} of {len(rows)} cases "
        "(n = 3 is too small for statistics; directional consistency only).",
        f"- **Directional consistency (Flat Crowd baseline):** {flat_hits} of {len(rows)} cases.",
        "",
        "> **Contamination & Verification Disclosure:** Case briefs are anonymized per SAD §7.9, "
        "but the author of the launch vectors may have prior knowledge of public outcomes. "
        "All case facts currently carry `\"verified\": false` pending human verification.",
        "",
        "## Direction Table",
        "",
        "| Case | Role | Known (`verified`) | Single-Shot LLM (`manual`) | "
        "Flat Crowd (`template`) | Full SwarmFork (`template`) | Median delta(net loyalty) |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    for r in rows:
        ss = r["single_shot"]
        ss_str = (
            ss["predicted_direction"] if ss["status"] == "filled" else "not run (manual)"
        )
        fl = r["flat_crowd"]
        fu = r["full_swarmfork"]
        md_lines.append(
            f"| {r['case_id']} | {r['role']} | {r['known_direction']} ({r['verified']}) | "
            f"{ss_str} | {fl['predicted_direction']} ({fl['delta_net_loyalty']:+.4f}) | "
            f"{fu['predicted_direction']} ({fu['median_delta_net_loyalty']:+.4f}) | "
            f"{fu['median_delta_net_loyalty']:+.4f} |"
        )

    md_lines.extend(
        [
            "",
            "## Worst-Branch Table",
            "",
            "| Case | Expected R | Worst Case R | P(Disaster) | Worst Path |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for r in rows:
        fu = r["full_swarmfork"]
        md_lines.append(
            f"| {r['case_id']} | {fu['expected_value']:+.4f} | {fu['worst_case']:+.4f} | "
            f"{fu['p_disaster']:.4f} | {fu['worst_branch']} |"
        )

    mismatches = [
        r for r in rows if r["full_swarmfork"]["predicted_direction"] != r["known_direction"]
    ]
    md_lines.extend(["", "## What the Model Got Wrong / Limitations"])
    if mismatches:
        for m in mismatches:
            md_lines.append(
                f"- **{m['case_id']}**: predicted `{m['full_swarmfork']['predicted_direction']}` "
                f"(median delta `{m['full_swarmfork']['median_delta_net_loyalty']:+.4f}`) vs "
                f"known `{m['known_direction']}`. With `llm.mode: off`, generic template shocks "
                "cannot capture domain-specific switching lock-in or inelastic demand."
            )
    else:
        md_lines.append(
            "- Full SwarmFork matched direction on all 3 cases with frozen defaults, though B2's "
            "net positive shift depends on the pre-registered primary-account loyalty weights and "
            "generic template events rather than empirical churn elasticity."
        )

    report_md = "\n".join(md_lines) + "\n"
    target_md = out_md or (RESULTS_DIR / "backtest.md")
    target_md.parent.mkdir(parents=True, exist_ok=True)
    target_md.write_text(report_md, encoding="utf-8")

    summary = {
        "mode": "template",
        "prereg_commit": "b9c69c0f8846939d105bad9d2d992d264482f445",
        "full_hits": full_hits,
        "flat_hits": flat_hits,
        "n_cases": len(rows),
        "rows": rows,
    }
    target_json = out_json or (RESULTS_DIR / "backtest.json")
    target_json.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
