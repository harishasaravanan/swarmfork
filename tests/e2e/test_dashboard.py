"""E2E tests verifying the zero-CDN offline dashboard and FastAPI static serving (G3)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from swarmfork.orchestrator.api import create_app

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD_DIR = ROOT / "dashboard"


def test_dashboard_has_all_assets_and_zero_cdn_links() -> None:
    """Dashboard files exist locally, vendor D3 + fonts, and contain zero external URLs."""
    required = [
        DASHBOARD_DIR / "index.html",
        DASHBOARD_DIR / "styles.css",
        DASHBOARD_DIR / "app.js",
        DASHBOARD_DIR / "tree.js",
        DASHBOARD_DIR / "crowd.js",
        DASHBOARD_DIR / "vendor" / "d3.v7.min.js",
        DASHBOARD_DIR / "vendor" / "fonts" / "poppins-500.woff2",
        DASHBOARD_DIR / "vendor" / "fonts" / "poppins-600.woff2",
        DASHBOARD_DIR / "vendor" / "fonts" / "inter-400.woff2",
        DASHBOARD_DIR / "vendor" / "fonts" / "inter-500.woff2",
    ]
    for path in required:
        assert path.is_file(), f"Missing dashboard asset: {path}"
        assert path.stat().st_size > 100

    html = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
    css = (DASHBOARD_DIR / "styles.css").read_text(encoding="utf-8")
    assert "http://" not in html and "https://" not in html
    assert "http://" not in css and "https://" not in css
    assert "d3.v7.min.js" in html
    assert "Mindforge" not in html and "mindforge" not in html.lower()


def test_fastapi_serves_dashboard_fonts_and_bundles(tmp_path: Path) -> None:
    """FastAPI serves dashboard index, JS/font assets, and saved bundles cleanly."""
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

    for asset in (
        "/dashboard/vendor/d3.v7.min.js",
        "/dashboard/vendor/fonts/poppins-500.woff2",
        "/dashboard/vendor/fonts/inter-400.woff2",
    ):
        assert client.get(asset).status_code == 200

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
