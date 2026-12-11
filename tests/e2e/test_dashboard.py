"""E2E tests verifying the zero-CDN offline dashboard and FastAPI static serving (G3)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from swarmfork.orchestrator.api import create_app

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD_DIR = ROOT / "dashboard"


def test_dashboard_has_all_assets_and_zero_cdn_links() -> None:
    """Dashboard files exist locally, vendor D3, and contain no external http/CDN scripts."""
    required = [
        DASHBOARD_DIR / "index.html",
        DASHBOARD_DIR / "styles.css",
        DASHBOARD_DIR / "app.js",
        DASHBOARD_DIR / "tree.js",
        DASHBOARD_DIR / "crowd.js",
        DASHBOARD_DIR / "vendor" / "d3.v7.min.js",
    ]
    for path in required:
        assert path.is_file(), f"Missing dashboard asset: {path}"
        assert path.stat().st_size > 100

    html = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
    assert "http://" not in html and "https://" not in html
    assert "d3.v7.min.js" in html


def test_fastapi_serves_dashboard_and_bundles(tmp_path: Path) -> None:
    """FastAPI serves dashboard index, JS assets, and saved bundles cleanly."""
    bundles_dir = ROOT / "results" / "bundles"
    app = create_app(
        runs_dir=tmp_path / "runs",
        bundles_dir=bundles_dir,
        dashboard_dir=DASHBOARD_DIR,
    )
    client = TestClient(app)

    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "SwarmFork" in r_home.text

    r_d3 = client.get("/dashboard/vendor/d3.v7.min.js")
    assert r_d3.status_code == 200

    r_list = client.get("/api/bundles")
    assert r_list.status_code == 200
    bundles = r_list.json()["bundles"]
    assert len(bundles) >= 1

    first_url = bundles[0]["url"]
    r_bundle = client.get(first_url)
    assert r_bundle.status_code == 200
    payload = r_bundle.json()
    assert len(payload["personas"]) == 500
    assert len(payload["nodes"]) == 40
