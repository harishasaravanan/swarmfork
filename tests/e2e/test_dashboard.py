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


def test_price_hike_contributions_match_engine_stance_change(tmp_path: Path) -> None:
    """Dashboard signed contributions sum to engine.py's exact pre-diffusion stance delta."""
    import math

    import numpy as np

    from swarmfork.crowd.engine import apply_reaction, impact_dict_to_vector
    from swarmfork.crowd.personas import personas_to_arrays

    app_js = (DASHBOARD_DIR / "app.js").read_text(encoding="utf-8")
    assert "mag * w * (2 * tVal - 1)" in app_js
    assert "than average" in app_js
    assert "softened the hit" in app_js
    assert "made it worse" in app_js
    assert "Counter-weight:" not in app_js
    assert "Not enough to offset:" not in app_js

    app = create_app(
        runs_dir=tmp_path / "runs",
        bundles_dir=tmp_path / "bundles",
        dashboard_dir=DASHBOARD_DIR,
    )
    client = TestClient(app)
    resp = client.post(
        "/api/run",
        json={
            "move": "milk price raised by 20rs per packet",
            "preset": "tech",
            "depth": 1,
            "mode": "off",
            "seed": 42,
        },
    )
    assert resp.status_code == 200
    run_id = resp.json()["run_id"]
    bundle = client.get(f"/api/run/{run_id}").json()

    n0 = bundle["nodes"][0]
    ev = n0["event"]
    mag = float(ev["magnitude"])
    impact = ev["impact"]
    gamma = float(bundle["config"]["gamma"])
    assert impact["price_sens"] < 0.0

    traits_arr, s0_arr = personas_to_arrays(bundle["personas"])
    impact_vec = impact_dict_to_vector(impact)
    engine_after = apply_reaction(s0_arr, traits_arr, impact_vec, magnitude=mag, gamma=gamma)

    # Verify per-persona dashboard contribution sum reproduces engine.py's exact reaction delta.
    for idx, p in enumerate(bundle["personas"]):
        contribs = {
            k: mag * float(impact[k]) * (2.0 * float(p["traits"][k]) - 1.0)
            for k in impact
        }
        total_contrib = sum(contribs.values())
        raw_dot = total_contrib / mag
        inertia = 0.3 + 0.4 * float(p["traits"]["loyalty"])
        expected_delta = mag * math.tanh(gamma * raw_dot) * (1.0 - inertia)
        expected_s1 = float(np.clip(s0_arr[idx] + expected_delta, -1.0, 1.0))

        assert abs(expected_s1 - float(engine_after[idx])) < 1e-9
        # Below-average price_sens softens the hit (> 0); above-average makes it worse (< 0).
        if p["traits"]["price_sens"] < 0.5:
            assert contribs["price_sens"] > 0.0
        elif p["traits"]["price_sens"] > 0.5:
            assert contribs["price_sens"] < 0.0

