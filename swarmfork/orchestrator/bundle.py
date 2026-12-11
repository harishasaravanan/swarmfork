"""Run orchestrator, bundle exporter, summary writer, and event-log rebuilder (SAD §4.4, §7.12)."""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

import yaml

from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.layout import assign_pca_layout
from swarmfork.crowd.metrics import compute_node_metrics
from swarmfork.crowd.personas import generate_personas, load_preset, personas_to_arrays
from swarmfork.decision.metrics import compute_plan_metrics
from swarmfork.futures.events import generate_events
from swarmfork.futures.tree import build_tree
from swarmfork.llm.adapter import LLMAdapter, normalize_mode
from swarmfork.orchestrator.bus import EventBus

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = ROOT / "config.yaml"

_FALLBACK_CONFIG: dict[str, Any] = {
    "seed": 42,
    "personas": 500,
    "depth": 3,
    "branching": 3,
    "gamma": 1.5,
    "lambda": 0.25,
    "beta": 1.3,
    "diffusion_steps": 2,
    "approval_threshold": 0.2,
    "churn_threshold": -0.4,
    "disaster_churn": 0.30,
    "churn_weight": 1.5,
    "mitigation_clamp": 0.5,
    "llm": {"mode": "off", "provider": "", "model": "", "max_usd": 5.0, "retries": 2},
}


def load_config(path: Path | None = None) -> dict[str, Any]:
    """Load ``config.yaml`` with safe defaults and normalized ``llm.mode``."""
    cfg = json.loads(json.dumps(_FALLBACK_CONFIG))
    target = path or DEFAULT_CONFIG_PATH
    if target.is_file():
        try:
            loaded = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
            if isinstance(loaded, dict):
                for key, val in loaded.items():
                    if key == "llm" and isinstance(val, dict):
                        cfg["llm"].update(val)
                    else:
                        cfg[key] = val
        except Exception:
            pass
    cfg["llm"]["mode"] = normalize_mode(cfg["llm"].get("mode"))
    return cfg


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug[:36] or "run"


def _write_summary_md(bundle: dict[str, Any], path: Path) -> None:
    pm = bundle["plan_metrics"]
    lines = [
        f"# SwarmFork Run Summary ({bundle['run_id']})",
        "",
        f"- **Move:** {bundle['move']}",
        f"- **Preset:** {bundle['preset']}",
        f"- **Mode:** `{bundle['mode']}`",
        f"- **Degraded:** `{bundle['degraded']}`"
        + (f" ({bundle['degraded_reason']})" if bundle.get("degraded_reason") else ""),
        f"- **Nodes:** {len(bundle['nodes'])}",
        "",
        "## Plan Metrics",
        f"- `expected_value`: **{pm['expected_value']:+.4f}** (`{bundle['mode']}`)",
        f"- `worst_case`: **{pm['worst_case']:+.4f}** (`{bundle['mode']}`)",
        f"- `worst_path`: `{' -> '.join(pm['worst_path'])}`",
        f"- `p_disaster`: **{pm['p_disaster']:.4f}** (`{bundle['mode']}`)",
        "",
        f"> Note: {bundle['labels']['assumptions']}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def rebuild_bundle_from_events(events_path: Path) -> dict[str, Any]:
    """Reconstruct a valid bundle from ``events.jsonl`` only (R10 & §4.4)."""
    records = [
        json.loads(line)
        for line in events_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    run_id = records[0]["run_id"] if records else "run-partial"
    move = "Unknown move"
    preset = "tech"
    mode = "template"
    config = dict(_FALLBACK_CONFIG)
    personas: list[dict[str, Any]] = []
    edges: list[list[float]] = []
    nodes: list[dict[str, Any]] = []
    plan_metrics: dict[str, Any] | None = None
    autowin: dict[str, Any] | None = None
    degraded = False
    reasons: list[str] = []
    saw_end = False

    for rec in records:
        etype = rec.get("type")
        payload = rec.get("payload") or {}
        if etype == "run.start":
            move = payload.get("move", move)
            preset = payload.get("preset", preset)
            mode = payload.get("mode", mode)
            config = payload.get("config", config)
        elif etype == "personas.ready":
            personas = payload.get("personas", personas)
            edges = payload.get("edges", edges)
        elif etype == "node.expanded":
            node = payload.get("node")
            if isinstance(node, dict):
                nodes.append(node)
        elif etype == "fallback.step":
            degraded = True
            if payload.get("reason"):
                reasons.append(str(payload["reason"]))
        elif etype == "metrics.ready":
            plan_metrics = payload.get("plan_metrics", plan_metrics)
        elif etype == "autowin.done":
            autowin = payload.get("autowin", autowin)
        elif etype == "run.end":
            saw_end = True
            if payload.get("degraded"):
                degraded = True
            if payload.get("degraded_reason"):
                reasons.append(str(payload["degraded_reason"]))

    if not personas:
        p_cfg = load_preset("tech")
        personas = generate_personas(p_cfg, n=500, seed=42)
        assign_pca_layout(personas, seed=42)
        degraded = True
        reasons.append("partial_event_log_missing_personas")

    if not nodes:
        degraded = True
        reasons.append("partial_event_log_missing_nodes")
        nodes = [
            {
                "id": "n0",
                "parent_id": None,
                "depth": 0,
                "event": {"name": move[:60], "type": "internal"},
                "path_probability": 1.0,
                "metrics": compute_node_metrics([p["initial_stance"] for p in personas]),
                "state": [p["initial_stance"] for p in personas],
            }
        ]

    if not saw_end:
        degraded = True
        reasons.append("partial_event_log_incomplete")

    if plan_metrics is None or not saw_end:
        plan_metrics = compute_plan_metrics(
            nodes,
            personas,
            churn_threshold=float(config.get("churn_threshold", -0.4)),
        )

    return {
        "schema_version": "1.0",
        "run_id": run_id,
        "move": move,
        "preset": preset,
        "mode": mode,
        "degraded": degraded,
        "degraded_reason": "; ".join(sorted(set(reasons))) if reasons else None,
        "config": config,
        "personas": personas,
        "edges": edges,
        "nodes": nodes,
        "plan_metrics": plan_metrics,
        "autowin": autowin,
        "labels": {
            "mode": mode,
            "assumptions": (
                "Default engine parameters and preset trait mixes are documented assumptions."
            ),
        },
    }


def run_simulation(
    move: str,
    *,
    preset: str = "tech",
    depth: int | None = None,
    mode: str | None = None,
    seed: int | None = None,
    run_id: str | None = None,
    runs_dir: Path | None = None,
    bundles_dir: Path | None = None,
    bundle_out: Path | None = None,
    include_edges: bool = True,
    adapter: LLMAdapter | None = None,
    bus_subscribers: list[Any] | None = None,
) -> dict[str, Any]:
    """Execute a complete SwarmFork simulation and write events, bundle, and summary."""
    cfg = load_config()
    eff_depth = int(depth if depth is not None else cfg["depth"])
    eff_seed = int(seed if seed is not None else cfg["seed"])
    eff_mode = normalize_mode(mode if mode is not None else cfg["llm"]["mode"])
    eff_run_id = run_id or f"run-{eff_seed}-{uuid.uuid4().hex[:8]}"

    base_runs_dir = runs_dir or (ROOT / "runs" / "tmp")
    run_dir = base_runs_dir / eff_run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    events_path = run_dir / "events.jsonl"
    if events_path.exists():
        events_path.unlink()

    bus = EventBus(eff_run_id, events_path)
    for sub in bus_subscribers or []:
        bus.subscribe(sub)

    llm = adapter or LLMAdapter(mode=eff_mode, model=str(cfg["llm"].get("model", "")))
    bundle_mode = "template" if llm.mode == "off" else llm.mode
    if bundle_mode == "record":
        bundle_mode = "live"

    degraded = False
    reasons: list[str] = []

    bus.emit(
        "run.start",
        {"move": move, "preset": preset, "mode": bundle_mode, "config": cfg},
    )

    try:
        preset_data = load_preset(preset)
        if preset_data.get("degraded"):
            degraded = True
            r = str(preset_data.get("degraded_reason") or "preset_fallback")
            reasons.append(r)
            bus.emit("fallback.step", {"stage": "personas", "reason": r})

        personas = generate_personas(preset_data, n=int(cfg["personas"]), seed=eff_seed)
        graph = build_social_graph(personas, k=6, p=0.1, seed=eff_seed)
        assign_pca_layout(personas, seed=eff_seed)
        traits, s0 = personas_to_arrays(personas)

        bus.emit(
            "personas.ready",
            {
                "count": len(personas),
                "preset": preset_data.get("name", preset),
                "personas": personas,
                "edges": graph.edges if include_edges else [],
            },
        )

        used_modes: set[str] = set()

        def _event_fn(
            mv: str,
            path_evs: list[dict[str, Any]],
            branching: int,
            node_seed: int,
        ) -> tuple[list[dict[str, Any]], bool, str | None]:
            ev_res = generate_events(
                mv,
                path_events=path_evs,
                adapter=llm,
                k=branching,
                retries=int(cfg["llm"].get("retries", 2)),
                seed=node_seed,
            )
            used_modes.add(ev_res.mode)
            if ev_res.degraded and ev_res.reason:
                bus.emit("fallback.step", {"stage": "events", "reason": ev_res.reason})
            return ev_res.events, ev_res.degraded, ev_res.reason

        def _on_node(node: dict[str, Any]) -> None:
            bus.emit("node.expanded", {"node": node})

        tree_res = build_tree(
            move,
            s0,
            traits,
            graph,
            depth=eff_depth,
            branching=int(cfg["branching"]),
            seed=eff_seed,
            gamma=float(cfg["gamma"]),
            lam=float(cfg["lambda"]),
            beta=float(cfg["beta"]),
            diffusion_steps=int(cfg["diffusion_steps"]),
            approval_threshold=float(cfg["approval_threshold"]),
            churn_threshold=float(cfg["churn_threshold"]),
            disaster_churn=float(cfg["disaster_churn"]),
            churn_weight=float(cfg["churn_weight"]),
            mitigation_clamp=float(cfg["mitigation_clamp"]),
            event_fn=_event_fn,
            mode=bundle_mode,
            on_node=_on_node,
        )

        if tree_res.degraded:
            degraded = True
            reasons.extend(tree_res.degraded_reasons)
        if used_modes == {"template"}:
            bundle_mode = "template"
        elif "replay" in used_modes and "live" not in used_modes:
            bundle_mode = "replay"

        bus.emit("tree.done", {"node_count": len(tree_res.nodes), "mode": bundle_mode})

        plan_metrics = compute_plan_metrics(
            tree_res.nodes,
            personas,
            churn_threshold=float(cfg["churn_threshold"]),
        )
        bus.emit("metrics.ready", {"plan_metrics": plan_metrics})

        degraded_reason = "; ".join(sorted(set(reasons))) if reasons else None
        bundle: dict[str, Any] = {
            "schema_version": "1.0",
            "run_id": eff_run_id,
            "move": move,
            "preset": str(preset_data.get("name", preset)),
            "mode": bundle_mode,
            "degraded": degraded,
            "degraded_reason": degraded_reason,
            "config": cfg,
            "personas": personas,
            "edges": graph.edges if include_edges else [],
            "nodes": tree_res.nodes,
            "plan_metrics": plan_metrics,
            "autowin": None,
            "labels": {
                "mode": bundle_mode,
                "assumptions": (
                    "Default engine parameters and preset trait mixes are documented assumptions."
                ),
            },
        }
        bus.emit("run.end", {"degraded": degraded, "degraded_reason": degraded_reason})
    except Exception as exc:
        # SAD §4.4 output guarantee: rebuild valid degraded bundle from events.jsonl.
        bus.emit(
            "fallback.step",
            {"stage": "orchestrator", "reason": f"run_error:{type(exc).__name__}"},
        )
        bundle = rebuild_bundle_from_events(events_path)
        bundle["degraded"] = True
        bundle["degraded_reason"] = f"run_error:{type(exc).__name__}"
        bus.emit("run.end", {"degraded": True, "degraded_reason": bundle["degraded_reason"]})

    serialized = json.dumps(bundle, separators=(",", ":"))
    (run_dir / "bundle.json").write_text(serialized, encoding="utf-8")
    _write_summary_md(bundle, run_dir / "summary.md")

    if bundle_out is not None:
        target_bundle = bundle_out
    else:
        b_dir = bundles_dir or (ROOT / "results" / "bundles")
        target_bundle = b_dir / f"{bundle['preset']}_{_slugify(move)}.json"
    target_bundle.parent.mkdir(parents=True, exist_ok=True)
    target_bundle.write_text(serialized, encoding="utf-8")
    return bundle
