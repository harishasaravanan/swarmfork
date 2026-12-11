"""End-to-end tests for FastAPI backend and WebSocket event stream (T3.1, SAD §8.1)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
from fastapi.testclient import TestClient

from swarmfork.orchestrator.api import create_app
from swarmfork.orchestrator.bundle import run_simulation

ROOT = Path(__file__).resolve().parents[2]
BUNDLE_SCHEMA = json.loads((ROOT / "contracts" / "bundle.schema.json").read_text(encoding="utf-8"))


def test_api_run_matches_cli_and_serves_nodes_voice_and_ws(tmp_path: Path) -> None:
    """API run produces identical plan metrics to CLI and serves node/voice/WS endpoints."""
    runs_dir = tmp_path / "runs"
    bundles_dir = tmp_path / "bundles"
    bundles_dir.mkdir(parents=True, exist_ok=True)

    app = create_app(runs_dir=runs_dir, bundles_dir=bundles_dir)
    client = TestClient(app)

    move = "Charge Rs 99/month for UPI transfers over Rs 5000"
    cli_bundle = run_simulation(
        move=move,
        preset="tech",
        depth=2,
        mode="off",
        seed=42,
        run_id="cli-ref",
        runs_dir=tmp_path / "cli_runs",
        bundle_out=bundles_dir / "cli_ref.json",
    )

    resp = client.post(
        "/api/run",
        json={"move": move, "preset": "tech", "depth": 2, "mode": "off", "seed": 42},
    )
    assert resp.status_code == 200
    run_id = resp.json()["run_id"]

    bundle_resp = client.get(f"/api/run/{run_id}")
    assert bundle_resp.status_code == 200
    api_bundle = bundle_resp.json()
    jsonschema.validate(api_bundle, BUNDLE_SCHEMA)
    assert api_bundle["plan_metrics"] == cli_bundle["plan_metrics"]

    node_resp = client.get(f"/api/node/{run_id}/n0")
    assert node_resp.status_code == 200
    assert len(node_resp.json()["state"]) == 500

    voice_resp = client.post(
        "/api/persona/voice",
        json={"run": run_id, "node": "n0", "persona_id": 0},
    )
    assert voice_resp.status_code == 200
    voice_data = voice_resp.json()
    assert voice_data["mode"] == "template"
    assert len(voice_data["text"]) > 10

    bundles_resp = client.get("/api/bundles")
    assert bundles_resp.status_code == 200
    names = [b["name"] for b in bundles_resp.json()["bundles"]]
    assert "cli_ref.json" in names

    with client.websocket_connect(f"/ws/{run_id}") as ws:
        events = []
        for _ in range(100):
            msg = ws.receive_json()
            events.append(msg)
            if msg["type"] == "run.end":
                break
        assert events[0]["type"] == "run.start"
        assert events[-1]["type"] == "run.end"
