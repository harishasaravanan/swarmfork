"""FastAPI server and WebSocket event stream for SwarmFork (SAD §8.1)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from swarmfork.decision.metrics import persona_reason
from swarmfork.orchestrator.bundle import ROOT, run_simulation


class RunRequest(BaseModel):
    """Request body for ``POST /api/run``."""

    move: str = Field(min_length=1)
    preset: str = "tech"
    depth: int | None = Field(default=None, ge=1, le=3)
    mode: str | None = None
    seed: int | None = None


class PersonaVoiceRequest(BaseModel):
    """Request body for ``POST /api/persona/voice``."""

    run: str
    node: str = "n0"
    persona_id: int = Field(ge=0)


class AutoWinRequest(BaseModel):
    """Request body for ``POST /api/autowin``."""

    run: str


def create_app(
    *,
    runs_dir: Path | None = None,
    bundles_dir: Path | None = None,
    dashboard_dir: Path | None = None,
) -> FastAPI:
    """Construct the SwarmFork FastAPI application."""
    eff_runs = runs_dir or (ROOT / "runs" / "tmp")
    eff_bundles = bundles_dir or (ROOT / "results" / "bundles")
    eff_dashboard = dashboard_dir or (ROOT / "dashboard")
    eff_runs.mkdir(parents=True, exist_ok=True)
    eff_bundles.mkdir(parents=True, exist_ok=True)

    app = FastAPI(title="SwarmFork API", version="0.1.0")
    run_store: dict[str, dict[str, Any]] = {}

    def _load_bundle(run_id: str) -> dict[str, Any]:
        if run_id in run_store:
            return run_store[run_id]
        path = eff_runs / run_id / "bundle.json"
        if path.is_file():
            bundle = json.loads(path.read_text(encoding="utf-8"))
            run_store[run_id] = bundle
            return bundle
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/run")
    def start_run(req: RunRequest) -> dict[str, str]:
        bundle = run_simulation(
            move=req.move,
            preset=req.preset,
            depth=req.depth,
            mode=req.mode,
            seed=req.seed,
            runs_dir=eff_runs,
            bundles_dir=eff_bundles,
        )
        run_id = bundle["run_id"]
        run_store[run_id] = bundle
        return {"run_id": run_id}

    @app.get("/api/run/{run_id}")
    def get_run(run_id: str) -> JSONResponse:
        return JSONResponse(_load_bundle(run_id))

    @app.get("/api/node/{run_id}/{node_id}")
    def get_node(run_id: str, node_id: str) -> JSONResponse:
        bundle = _load_bundle(run_id)
        for node in bundle.get("nodes", []):
            if node.get("id") == node_id:
                return JSONResponse(node)
        raise HTTPException(status_code=404, detail=f"Node '{node_id}' not found")

    @app.post("/api/persona/voice")
    def persona_voice(req: PersonaVoiceRequest) -> dict[str, Any]:
        bundle = _load_bundle(req.run)
        personas = bundle.get("personas", [])
        if req.persona_id >= len(personas):
            raise HTTPException(status_code=404, detail="Persona not found")
        persona = personas[req.persona_id]

        node = next(
            (n for n in bundle.get("nodes", []) if n.get("id") == req.node),
            bundle["nodes"][0],
        )
        state = node.get("state") or []
        stance = (
            float(state[req.persona_id])
            if req.persona_id < len(state)
            else float(persona.get("initial_stance", 0.0))
        )
        text = persona_reason(persona, stance, node.get("event"))
        return {
            "persona_id": req.persona_id,
            "node_id": node.get("id"),
            "stance": stance,
            "text": text,
            "mode": "template",
            "degraded": False,
        }

    @app.post("/api/autowin")
    def run_autowin(req: AutoWinRequest) -> JSONResponse:
        bundle = _load_bundle(req.run)
        try:
            from swarmfork.decision.autowin import apply_autowin

            updated = apply_autowin(bundle)
            run_store[req.run] = updated
            (eff_runs / req.run / "bundle.json").write_text(
                json.dumps(updated, separators=(",", ":")),
                encoding="utf-8",
            )
            return JSONResponse(updated)
        except ImportError:
            return JSONResponse(
                {
                    **bundle,
                    "degraded": True,
                    "degraded_reason": "autowin_pending_P4",
                }
            )

    @app.get("/api/bundles")
    def list_bundles() -> dict[str, list[dict[str, Any]]]:
        items: list[dict[str, Any]] = []
        for p in sorted(eff_bundles.glob("*.json")):
            items.append(
                {
                    "name": p.name,
                    "url": f"/results/bundles/{p.name}",
                    "size_bytes": p.stat().st_size,
                }
            )
        return {"bundles": items}

    @app.websocket("/ws/{run_id}")
    async def stream_events(websocket: WebSocket, run_id: str) -> None:
        await websocket.accept()
        events_path = eff_runs / run_id / "events.jsonl"
        try:
            if events_path.is_file():
                for line in events_path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        await websocket.send_json(json.loads(line))
            else:
                await websocket.send_json(
                    {"type": "fallback.step", "run_id": run_id, "payload": {"reason": "no_log"}}
                )
        except WebSocketDisconnect:
            return
        await websocket.close()

    results_root = eff_bundles.parent
    if results_root.is_dir():
        app.mount("/results", StaticFiles(directory=str(results_root)), name="results")

    if eff_dashboard.is_dir():
        @app.get("/")
        def serve_index() -> RedirectResponse:
            return RedirectResponse(url="/dashboard/index.html")

        app.mount("/dashboard", StaticFiles(directory=str(eff_dashboard)), name="dashboard")

    return app


app = create_app()
