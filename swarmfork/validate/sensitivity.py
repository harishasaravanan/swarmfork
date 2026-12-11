"""100-run sensitivity sweep over parameters, trait means, and seeds (SAD §7.10)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import kendalltau

from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.metrics import compute_node_metrics
from swarmfork.crowd.personas import generate_personas, load_preset, personas_to_arrays
from swarmfork.decision.autowin import _select_template_mitigation
from swarmfork.decision.metrics import collect_objections, compute_plan_metrics
from swarmfork.futures.tree import build_tree
from swarmfork.orchestrator.bundle import ROOT, load_config

RESULTS_DIR = ROOT / "results"


def _net_loyalty(metrics: dict[str, Any]) -> float:
    return float(metrics["approval"]) - float(metrics["churn"])


def _direction_label(delta_val: float) -> str:
    if delta_val > 1e-9:
        return "positive"
    if delta_val < -1e-9:
        return "negative"
    return "neutral"


def _eval_pair(
    move: str,
    preset_data: dict[str, Any],
    cfg: dict[str, Any],
    *,
    persona_seed: int,
    graph_seed: int,
    tree_seed: int,
    gamma: float,
    lam: float,
    beta: float,
    trait_shift: np.ndarray | None,
    depth: int,
    fixed_children: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    personas = generate_personas(preset_data, n=int(cfg["personas"]), seed=persona_seed)
    traits, s0 = personas_to_arrays(personas)
    if trait_shift is not None:
        traits = np.clip(traits + trait_shift, 0.0, 1.0)
        for i, p in enumerate(personas):
            for col, k in enumerate(p["traits"].keys()):
                p["traits"][k] = round(float(traits[i, col]), 4)

    graph = build_social_graph(personas, k=6, p=0.1, seed=graph_seed)
    m0 = compute_node_metrics(
        s0,
        approval_threshold=float(cfg["approval_threshold"]),
        churn_threshold=float(cfg["churn_threshold"]),
        disaster_churn=float(cfg["disaster_churn"]),
        churn_weight=float(cfg["churn_weight"]),
    )
    base_nl = _net_loyalty(m0)

    tree = build_tree(
        move,
        s0,
        traits,
        graph,
        depth=depth,
        branching=int(cfg["branching"]),
        seed=tree_seed,
        gamma=gamma,
        lam=lam,
        beta=beta,
        diffusion_steps=int(cfg["diffusion_steps"]),
        approval_threshold=float(cfg["approval_threshold"]),
        churn_threshold=float(cfg["churn_threshold"]),
        disaster_churn=float(cfg["disaster_churn"]),
        churn_weight=float(cfg["churn_weight"]),
        mitigation_clamp=float(cfg["mitigation_clamp"]),
        fixed_children=fixed_children,
        mode="template",
    )
    pm = compute_plan_metrics(
        tree.nodes,
        personas,
        churn_threshold=float(cfg["churn_threshold"]),
    )
    leaves = [n for n in tree.nodes if n["depth"] == depth]
    leaf_values = [float(n["metrics"]["value_r"]) for n in leaves]
    median_delta = float(np.median([_net_loyalty(n["metrics"]) - base_nl for n in leaves]))

    # Compare against Auto-Win variant over the exact same futures.
    worst_3 = sorted(leaves, key=lambda n: float(n["metrics"]["value_r"]))[:3]
    objections = collect_objections(
        worst_3,
        personas,
        churn_threshold=float(cfg["churn_threshold"]),
    )
    proposal = _select_template_mitigation(move, objections, float(cfg["mitigation_clamp"]))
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
        depth=depth,
        branching=int(cfg["branching"]),
        seed=tree_seed,
        gamma=gamma,
        lam=lam,
        beta=beta,
        diffusion_steps=int(cfg["diffusion_steps"]),
        approval_threshold=float(cfg["approval_threshold"]),
        churn_threshold=float(cfg["churn_threshold"]),
        disaster_churn=float(cfg["disaster_churn"]),
        churn_weight=float(cfg["churn_weight"]),
        shock_dampening=float(proposal["shock_dampening"]),
        mitigation_clamp=float(cfg["mitigation_clamp"]),
        launch_event=launch_event,
        fixed_children=tree.children_by_parent,
        mode="scripted",
    )
    aw_pm = compute_plan_metrics(
        aw_tree.nodes,
        personas,
        churn_threshold=float(cfg["churn_threshold"]),
    )

    return {
        "expected_value": float(pm["expected_value"]),
        "autowin_expected_value": float(aw_pm["expected_value"]),
        "top_plan": "autowin" if aw_pm["expected_value"] >= pm["expected_value"] else "original",
        "direction": _direction_label(median_delta),
        "leaf_values": leaf_values,
        "children_by_parent": tree.children_by_parent,
    }


def run_sensitivity(
    *,
    move: str = "Charge Rs 99/month for UPI transfers over Rs 5000",
    preset: str = "tech",
    n_runs: int = 100,
    depth: int | None = None,
    seed: int = 42,
    out_json: Path | None = None,
    out_md: Path | None = None,
    out_png: Path | None = None,
) -> dict[str, Any]:
    """Run N perturbed simulations and report stability + histogram plot."""
    cfg = load_config()
    eff_depth = int(depth if depth is not None else cfg["depth"])
    preset_data = load_preset(preset)

    base = _eval_pair(
        move,
        preset_data,
        cfg,
        persona_seed=seed,
        graph_seed=seed,
        tree_seed=seed,
        gamma=float(cfg["gamma"]),
        lam=float(cfg["lambda"]),
        beta=float(cfg["beta"]),
        trait_shift=None,
        depth=eff_depth,
    )

    rng = np.random.default_rng(seed)
    expected_vals: list[float] = []
    dir_matches = 0
    plan_matches = 0
    taus: list[float] = []

    for i in range(n_runs):
        g_mult = float(rng.uniform(0.8, 1.2))
        l_mult = float(rng.uniform(0.8, 1.2))
        b_mult = float(rng.uniform(0.8, 1.2))
        t_shift = rng.uniform(-0.05, 0.05, size=6)
        p_seed = int(seed + 100 + i)
        gr_seed = int(seed + 1000 + i)

        res = _eval_pair(
            move,
            preset_data,
            cfg,
            persona_seed=p_seed,
            graph_seed=gr_seed,
            tree_seed=seed,
            gamma=float(cfg["gamma"]) * g_mult,
            lam=float(cfg["lambda"]) * l_mult,
            beta=float(cfg["beta"]) * b_mult,
            trait_shift=t_shift,
            depth=eff_depth,
            fixed_children=base["children_by_parent"],
        )
        expected_vals.append(round(res["expected_value"], 6))
        if res["direction"] == base["direction"]:
            dir_matches += 1
        if res["top_plan"] == base["top_plan"]:
            plan_matches += 1
        tau_val = kendalltau(base["leaf_values"], res["leaf_values"]).statistic
        if not np.isnan(tau_val):
            taus.append(float(tau_val))

    dir_pct = round(100.0 * dir_matches / max(1, n_runs), 2)
    plan_pct = round(100.0 * plan_matches / max(1, n_runs), 2)
    mean_tau = round(float(np.mean(taus)) if taus else 1.0, 4)

    os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    target_png = out_png or (RESULTS_DIR / "figures" / "sensitivity.png")
    target_png.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(expected_vals, bins=min(20, max(5, n_runs // 4)), color="#2563eb", alpha=0.75)
    ax.axvline(base["expected_value"], color="#ef4444", linestyle="--", linewidth=2, label="Base")
    ax.set_title(f"Sensitivity Sweep (N={n_runs}, mode=template, preset={preset})")
    ax.set_xlabel("Expected Value R")
    ax.set_ylabel("Count")
    ax.legend()
    fig.tight_layout()
    fig.savefig(target_png, dpi=120)
    plt.close(fig)

    fig_rel = (
        str(target_png.relative_to(ROOT))
        if target_png.is_relative_to(ROOT)
        else str(target_png)
    )
    report = {
        "mode": "template",
        "move": move,
        "preset": preset,
        "n_runs": n_runs,
        "depth": eff_depth,
        "base_expected_value": round(base["expected_value"], 6),
        "base_direction": base["direction"],
        "base_top_plan": base["top_plan"],
        "direction_stability_pct": dir_pct,
        "top_plan_stability_pct": plan_pct,
        "mean_kendall_tau": mean_tau,
        "expected_values": expected_vals,
        "figure": fig_rel,
    }

    target_json = out_json or (RESULTS_DIR / "sensitivity.json")
    target_json.parent.mkdir(parents=True, exist_ok=True)
    target_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    md_lines = [
        "# Sensitivity Sweep (SAD §7.10)",
        "",
        f"- **Mode:** `template` (`N = {n_runs}`, `preset = {preset}`, `depth = {eff_depth}`)",
        "- **Perturbations:** `gamma`, `lambda`, `beta` (±20%); "
        "trait means (±0.05); persona/graph seeds",
        f"- **Base expected value (R):** `{report['base_expected_value']:+.4f}`",
        f"- **Base direction:** `{report['base_direction']}` | "
        f"**Base top plan:** `{report['base_top_plan']}`",
        f"- **Direction stability:** **{dir_pct:.1f}%**",
        f"- **Top-ranked plan stability (Original vs Auto-Win):** **{plan_pct:.1f}%**",
        f"- **Mean leaf-ordering Kendall tau:** **{mean_tau:.4f}**",
    ]
    target_md = out_md or (RESULTS_DIR / "sensitivity.md")
    target_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report
