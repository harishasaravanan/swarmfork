"""Ablation A1 (and optional A2/A3) tables and summary plots (SAD §7.11)."""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any

from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.personas import generate_personas, load_preset, personas_to_arrays
from swarmfork.decision.metrics import compute_plan_metrics
from swarmfork.futures.tree import build_tree
from swarmfork.orchestrator.bundle import ROOT, load_config
from swarmfork.validate.backtest import run_backtest

RESULTS_DIR = ROOT / "results"


def run_ablation_a1(
    *,
    backtest_json: Path | None = None,
    out_csv: Path | None = None,
    out_png: Path | None = None,
) -> dict[str, Any]:
    """Compare single-shot LLM (manual) vs flat crowd vs full SwarmFork on B1-B3."""
    bt_path = backtest_json or (RESULTS_DIR / "backtest.json")
    if bt_path.is_file():
        bt = json.loads(bt_path.read_text(encoding="utf-8"))
    else:
        bt = run_backtest()

    rows: list[dict[str, Any]] = []
    for item in bt.get("rows", []):
        cid = item["case_id"]
        known = item["known_direction"]

        ss = item["single_shot"]
        ss_pred = ss["predicted_direction"] if ss["status"] == "filled" else "not run"
        rows.append(
            {
                "case_id": cid,
                "system": "single_shot_llm",
                "mode": ss["mode"],
                "known_direction": known,
                "predicted_direction": ss_pred,
                "match": int(ss_pred == known) if ss_pred != "not run" else "",
                "score_delta_net_loyalty": "",
            }
        )

        fl = item["flat_crowd"]
        rows.append(
            {
                "case_id": cid,
                "system": "flat_crowd",
                "mode": fl["mode"],
                "known_direction": known,
                "predicted_direction": fl["predicted_direction"],
                "match": int(fl["predicted_direction"] == known),
                "score_delta_net_loyalty": fl["delta_net_loyalty"],
            }
        )

        fu = item["full_swarmfork"]
        rows.append(
            {
                "case_id": cid,
                "system": "full_swarmfork",
                "mode": fu["mode"],
                "known_direction": known,
                "predicted_direction": fu["predicted_direction"],
                "match": int(fu["predicted_direction"] == known),
                "score_delta_net_loyalty": fu["median_delta_net_loyalty"],
            }
        )

    target_csv = out_csv or (RESULTS_DIR / "ablation_a1.csv")
    target_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "case_id",
        "system",
        "mode",
        "known_direction",
        "predicted_direction",
        "match",
        "score_delta_net_loyalty",
    ]
    with target_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    target_png = out_png or (RESULTS_DIR / "figures" / "ablation_a1.png")
    target_png.parent.mkdir(parents=True, exist_ok=True)

    case_ids = [r["case_id"] for r in bt.get("rows", [])]
    flat_vals = [float(r["flat_crowd"]["delta_net_loyalty"]) for r in bt.get("rows", [])]
    full_vals = [
        float(r["full_swarmfork"]["median_delta_net_loyalty"]) for r in bt.get("rows", [])
    ]

    x = list(range(len(case_ids)))
    w = 0.35
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(
        [i - w / 2 for i in x],
        flat_vals,
        width=w,
        label="Flat Crowd (template)",
        color="#94a3b8",
    )
    ax.bar(
        [i + w / 2 for i in x],
        full_vals,
        width=w,
        label="Full SwarmFork (template)",
        color="#2563eb",
    )
    ax.axhline(0.0, color="#334155", linewidth=1)
    ax.set_xticks(x)
    ax.set_xticklabels(case_ids)
    ax.set_ylabel("Delta Net Loyalty (vs s0)")
    ax.set_title("Ablation A1: Flat Crowd vs Full SwarmFork (single-shot LLM: not run)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(target_png, dpi=120)
    plt.close(fig)

    return {"rows": rows, "csv": str(target_csv), "figure": str(target_png)}


def run_ablation_a2_a3(
    *,
    move: str = "Charge Rs 99/month for UPI transfers over Rs 5000",
    preset: str = "tech",
    out_csv: Path | None = None,
) -> list[dict[str, Any]]:
    """Tier-3 ablations: depth 1/2/3 (A2) and 100 vs 500 personas (A3)."""
    cfg = load_config()
    seed = int(cfg["seed"])
    preset_data = load_preset(preset)
    rows: list[dict[str, Any]] = []

    for n_personas, depth in [(500, 1), (500, 2), (500, 3), (100, 3)]:
        personas = generate_personas(preset_data, n=n_personas, seed=seed)
        graph = build_social_graph(personas, k=6, p=0.1, seed=seed)
        traits, s0 = personas_to_arrays(personas)
        tree = build_tree(
            move,
            s0,
            traits,
            graph,
            depth=depth,
            branching=int(cfg["branching"]),
            seed=seed,
            gamma=float(cfg["gamma"]),
            lam=float(cfg["lambda"]),
            beta=float(cfg["beta"]),
            diffusion_steps=int(cfg["diffusion_steps"]),
            mode="template",
        )
        pm = compute_plan_metrics(tree.nodes, personas)
        rows.append(
            {
                "ablation": "A3_personas" if n_personas == 100 else "A2_depth",
                "personas": n_personas,
                "depth": depth,
                "nodes": len(tree.nodes),
                "mode": "template",
                "expected_value": pm["expected_value"],
                "worst_case": pm["worst_case"],
                "p_disaster": pm["p_disaster"],
            }
        )

    target_csv = out_csv or (RESULTS_DIR / "ablation_a2_a3.csv")
    target_csv.parent.mkdir(parents=True, exist_ok=True)
    with target_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "ablation",
                "personas",
                "depth",
                "nodes",
                "mode",
                "expected_value",
                "worst_case",
                "p_disaster",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return rows
