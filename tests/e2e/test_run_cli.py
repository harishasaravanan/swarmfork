"""End-to-end tests for event log, bundle exporter, and CLI run (T2.5, SAD §4.4 & §7.12)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import jsonschema

from swarmfork.orchestrator.bundle import rebuild_bundle_from_events, run_simulation

ROOT = Path(__file__).resolve().parents[2]
BUNDLE_SCHEMA = json.loads((ROOT / "contracts" / "bundle.schema.json").read_text(encoding="utf-8"))


def test_run_simulation_writes_valid_bundle_events_and_summary(tmp_path: Path) -> None:
    """Full depth-3 run with LLM=off emits events.jsonl, bundle.json, and summary.md."""
    runs_dir = tmp_path / "runs"
    bundle_out = tmp_path / "out_bundle.json"

    bundle = run_simulation(
        move="Charge Rs 99/month for UPI transfers over Rs 5000",
        preset="tech",
        depth=3,
        mode="off",
        seed=42,
        run_id="run-e2e-test",
        runs_dir=runs_dir,
        bundle_out=bundle_out,
    )

    jsonschema.validate(bundle, BUNDLE_SCHEMA)
    assert bundle["mode"] == "template"
    assert bundle["degraded"] is False
    assert len(bundle["personas"]) == 500
    assert len(bundle["nodes"]) == 40
    assert bundle_out.is_file()
    assert bundle_out.stat().st_size < 5 * 1024 * 1024

    run_dir = runs_dir / "run-e2e-test"
    events_path = run_dir / "events.jsonl"
    assert events_path.is_file()
    assert (run_dir / "bundle.json").is_file()
    assert (run_dir / "summary.md").is_file()

    event_types = [
        json.loads(line)["type"]
        for line in events_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert event_types[0] == "run.start"
    assert "personas.ready" in event_types
    assert event_types.count("node.expanded") == 40
    assert "tree.done" in event_types
    assert "metrics.ready" in event_types
    assert event_types[-1] == "run.end"


def test_rebuild_bundle_from_truncated_events_jsonl(tmp_path: Path) -> None:
    """R10/§4.4: Truncated events.jsonl still rebuilds a valid degraded partial bundle."""
    runs_dir = tmp_path / "runs"
    run_simulation(
        move="Raise monthly plan price by 15%",
        preset="campus",
        depth=2,
        mode="off",
        seed=42,
        run_id="run-trunc",
        runs_dir=runs_dir,
        bundle_out=tmp_path / "trunc_bundle.json",
    )

    events_path = runs_dir / "run-trunc" / "events.jsonl"
    lines = events_path.read_text(encoding="utf-8").splitlines()
    # Keep run.start, personas.ready, and first 4 node.expanded events (truncate tail)
    truncated = "\n".join(lines[:6]) + "\n"
    trunc_path = tmp_path / "truncated_events.jsonl"
    trunc_path.write_text(truncated, encoding="utf-8")

    rebuilt = rebuild_bundle_from_events(trunc_path)
    jsonschema.validate(rebuilt, BUNDLE_SCHEMA)
    assert rebuilt["degraded"] is True
    assert "partial_event_log" in (rebuilt["degraded_reason"] or "")
    assert len(rebuilt["nodes"]) == 4


def test_cli_run_command_succeeds(tmp_path: Path) -> None:
    """`python -m swarmfork run` executes cleanly and writes the requested bundle."""
    out_file = tmp_path / "cli_bundle.json"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "swarmfork",
            "run",
            "--move",
            "Charge Rs 99/month for UPI transfers over Rs 5000",
            "--preset",
            "tech",
            "--depth",
            "2",
            "--out",
            str(out_file),
            "--runs-dir",
            str(tmp_path / "runs"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "mode=template" in proc.stdout
    bundle = json.loads(out_file.read_text(encoding="utf-8"))
    jsonschema.validate(bundle, BUNDLE_SCHEMA)
    assert len(bundle["nodes"]) == 13
