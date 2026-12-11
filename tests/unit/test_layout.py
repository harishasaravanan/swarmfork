"""Unit tests for PCA 2D layout, preset JSON backup export, and trait histograms (T1.5)."""

from __future__ import annotations

import json
from pathlib import Path

from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.layout import (
    assign_pca_layout,
    export_preset_backups,
    plot_trait_histograms,
)
from swarmfork.crowd.personas import generate_personas, load_preset


def test_pca_layout_is_seeded_spread_and_updates_personas() -> None:
    """PCA 2D layout assigns distinct, bounded, reproducible xy coordinates."""
    p1 = generate_personas(load_preset("tech"), n=500, seed=42)
    p2 = generate_personas(load_preset("tech"), n=500, seed=42)

    xy1 = assign_pca_layout(p1, seed=42)
    xy2 = assign_pca_layout(p2, seed=42)

    assert xy1.shape == (500, 2)
    assert (xy1 == xy2).all()
    # Non-degenerate spread in both axes
    assert xy1[:, 0].std() > 0.1
    assert xy1[:, 1].std() > 0.1
    # Coordinates written onto personas
    assert p1[0]["xy"] == [round(float(xy1[0, 0]), 4), round(float(xy1[0, 1]), 4)]


def test_export_preset_backups_and_plot_histograms(tmp_path: Path) -> None:
    """Preset backups write valid JSON and histogram PNG is created."""
    presets_dir = tmp_path / "presets"
    paths = export_preset_backups(["tech"], out_dir=presets_dir, n=500, seed=42)
    assert len(paths) == 1
    data = json.loads(paths[0].read_text(encoding="utf-8"))
    assert len(data["personas"]) == 500
    assert data["personas"][0]["xy"] != [0.0, 0.0]

    # Plot trait histograms for tech preset
    personas = generate_personas(load_preset("tech"), n=500, seed=42)
    build_social_graph(personas, seed=42)
    assign_pca_layout(personas, seed=42)
    fig_path = tmp_path / "hist.png"
    out_fig = plot_trait_histograms({"tech": personas}, out_path=fig_path)
    assert out_fig.is_file()
    assert out_fig.stat().st_size > 1000
