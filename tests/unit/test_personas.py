"""Unit tests for preset YAMLs and seeded 500-persona generator (T1.1)."""

from __future__ import annotations

from pathlib import Path

import pytest

from swarmfork.crowd.personas import (
    TRAIT_NAMES,
    generate_personas,
    load_preset,
)

PRESET_NAMES = ["tech", "campus", "enterprise"]


@pytest.mark.parametrize("preset_name", PRESET_NAMES)
def test_preset_loads_and_generates_500_personas(preset_name: str) -> None:
    """Each preset generates 500 personas with valid traits, segments, bios, and stances."""
    preset = load_preset(preset_name)
    personas = generate_personas(preset, n=500, seed=42)
    assert len(personas) == 500

    segments = {s["name"] for s in preset["segments"]}
    for idx, p in enumerate(personas):
        assert p["id"] == idx
        assert p["segment"] in segments
        assert isinstance(p["bio"], str) and len(p["bio"]) > 10
        assert -1.0 <= p["initial_stance"] <= 1.0
        assert set(p["traits"].keys()) == set(TRAIT_NAMES)
        for val in p["traits"].values():
            assert 0.0 <= val <= 1.0


def test_persona_generation_is_seeded_and_reproducible() -> None:
    """Same preset and seed must produce bit-identical personas."""
    preset = load_preset("tech")
    p1 = generate_personas(preset, n=500, seed=123)
    p2 = generate_personas(preset, n=500, seed=123)
    p3 = generate_personas(preset, n=500, seed=999)
    assert p1 == p2
    assert p1 != p3


def test_presets_differ_meaningfully_in_trait_means() -> None:
    """Campus Gen-Z should be more price-sensitive than Enterprise Buyers."""
    campus = generate_personas(load_preset("campus"), n=500, seed=42)
    enterprise = generate_personas(load_preset("enterprise"), n=500, seed=42)

    mean_campus_price = sum(p["traits"]["price_sens"] for p in campus) / len(campus)
    mean_ent_price = sum(p["traits"]["price_sens"] for p in enterprise) / len(enterprise)
    assert mean_campus_price > mean_ent_price + 0.15


def test_unknown_preset_falls_back_cleanly(tmp_path: Path) -> None:
    """Unknown preset name falls back to tech preset rather than crashing (SAD §4.4)."""
    preset = load_preset("nonexistent_preset")
    assert preset["name"] == "tech"
    assert preset["degraded"] is True
