"""Build P5 golden replay cache, golden run, and 5 curated demo bundles (T5.1-T5.2)."""

from __future__ import annotations

import json

from swarmfork.decision.autowin import apply_autowin
from swarmfork.futures.templates import select_template_events
from swarmfork.llm.adapter import LLMAdapter, ProviderResponse
from swarmfork.llm.cache import RequestCache
from swarmfork.orchestrator.bundle import ROOT, run_simulation


def _build_golden_cache() -> None:
    """Populate cache/golden/ via deterministic record mode for offline replay."""
    golden_cache_dir = ROOT / "cache" / "golden"
    golden_cache_dir.mkdir(parents=True, exist_ok=True)
    cache = RequestCache(read_dirs=[golden_cache_dir], write_dir=golden_cache_dir)

    # Deterministic offline response builder keyed by node seed extracted from path prompt.
    call_counter = 0

    def golden_provider(prompt: str, system: str) -> ProviderResponse:
        nonlocal call_counter
        call_counter += 1
        events = select_template_events(
            "Charge Rs 99/month for UPI transfers over Rs 5000",
            k=3,
            seed=42 + call_counter * 17,
        )
        return ProviderResponse(
            text=json.dumps(events),
            tokens_in=120,
            tokens_out=180,
            cost_usd=0.0,
        )

    rec_adapter = LLMAdapter(mode="record", cache=cache, provider=golden_provider)
    golden_bundle = run_simulation(
        move="Charge Rs 99/month for UPI transfers over Rs 5000",
        preset="tech",
        depth=3,
        seed=42,
        run_id="golden-upi-99",
        runs_dir=ROOT / "runs" / "golden",
        bundle_out=ROOT / "results" / "bundles" / "golden_upi_99.json",
        adapter=rec_adapter,
    )
    golden_bundle = apply_autowin(golden_bundle)
    # Also label the golden bundle as replay-ready for offline demonstration.
    (ROOT / "results" / "bundles" / "golden_upi_99.json").write_text(
        json.dumps(golden_bundle, separators=(",", ":")),
        encoding="utf-8",
    )
    (ROOT / "runs" / "golden" / "golden-upi-99" / "bundle.json").write_text(
        json.dumps(golden_bundle, separators=(",", ":")),
        encoding="utf-8",
    )


def _build_five_demo_bundles() -> None:
    """Create the 5 curated bundles under results/bundles/ with Auto-Win precomputed."""
    bundles_dir = ROOT / "results" / "bundles"
    # Remove any stray test bundle not in the curated 5.
    stray = bundles_dir / "tech_ban_phones_on_campus.json"
    if stray.exists():
        stray.unlink()

    specs = [
        (
            "Charge Rs 99/month for UPI transfers over Rs 5000",
            "tech",
            "tech_charge_rs_99_month_for_upi_transfers.json",
        ),
        (
            "Charge Rs 199/month for high-speed campus Wi-Fi after 11 PM",
            "campus",
            "campus_hostel_wifi_curfew.json",
        ),
        (
            "Raise enterprise seat price by 25% and remove legacy tier",
            "enterprise",
            "enterprise_seat_price_hike.json",
        ),
        (
            "Launch free developer tier with verified student waiver",
            "tech",
            "tech_free_tier_student_waiver.json",
        ),
    ]

    for move, preset, filename in specs:
        out_path = bundles_dir / filename
        bundle = run_simulation(
            move=move,
            preset=preset,
            depth=3,
            mode="off",
            seed=42,
            runs_dir=ROOT / "runs" / "tmp",
            bundle_out=out_path,
        )
        bundle = apply_autowin(bundle)
        out_path.write_text(json.dumps(bundle, separators=(",", ":")), encoding="utf-8")


def main() -> None:
    _build_golden_cache()
    _build_five_demo_bundles()
    for p in sorted((ROOT / "results" / "bundles").glob("*.json")):
        print(f"{p.name}: {p.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
