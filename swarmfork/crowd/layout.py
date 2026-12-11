"""PCA 2D dot layout, preset JSON backup export, and trait histogram plotting (SAD §7.1, R1)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import numpy as np

from swarmfork.crowd.graph import build_social_graph
from swarmfork.crowd.personas import (
    DEFAULT_PRESETS_DIR,
    TRAIT_NAMES,
    generate_personas,
    load_preset,
    personas_to_arrays,
)

DEFAULT_FIGURES_DIR = Path(__file__).resolve().parents[2] / "results" / "figures"


def _pca_2d(traits: np.ndarray) -> np.ndarray:
    """Project (n, 6) trait matrix to 2D using sklearn PCA, falling back to NumPy SVD."""
    n = traits.shape[0]
    if n < 2:
        return np.zeros((n, 2), dtype=np.float64)

    centered = traits - traits.mean(axis=0, keepdims=True)
    try:
        from sklearn.decomposition import PCA

        coords = PCA(n_components=2, random_state=0).fit_transform(centered)
    except Exception:
        _, _, vt = np.linalg.svd(centered, full_matrices=False)
        coords = centered @ vt[:2].T

    # Stabilize sign per axis so layout orientation is deterministic across implementations.
    for col in range(2):
        idx = int(np.argmax(np.abs(coords[:, col])))
        if coords[idx, col] < 0.0:
            coords[:, col] *= -1.0

    # Normalize to roughly [-1, 1] for clean Canvas rendering.
    max_abs = float(np.max(np.abs(coords)))
    if max_abs > 1e-9:
        coords = coords / max_abs
    return coords


def assign_pca_layout(
    personas: list[dict[str, Any]],
    seed: int = 42,
    jitter_std: float = 0.03,
) -> np.ndarray:
    """Compute fixed 2D PCA coordinates + small seeded jitter and store in ``personas``."""
    traits, _ = personas_to_arrays(personas)
    coords = _pca_2d(traits)
    if coords.shape[0] > 0 and jitter_std > 0.0:
        rng = np.random.default_rng(seed)
        coords = coords + rng.normal(0.0, jitter_std, size=coords.shape)
    coords = np.clip(coords, -1.2, 1.2)

    for i, persona in enumerate(personas):
        persona["xy"] = [round(float(coords[i, 0]), 4), round(float(coords[i, 1]), 4)]
    return coords


def export_preset_backups(
    preset_names: list[str] | None = None,
    out_dir: Path | None = None,
    n: int = 500,
    seed: int = 42,
) -> list[Path]:
    """Generate and save ``<preset>.personas.json`` backup copies (SAD §4.4)."""
    names = preset_names or ["tech", "campus", "enterprise"]
    target_dir = out_dir or DEFAULT_PRESETS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    for name in names:
        preset = load_preset(name)
        personas = generate_personas(preset, n=n, seed=seed)
        graph = build_social_graph(personas, seed=seed)
        assign_pca_layout(personas, seed=seed)

        payload = {
            "preset": preset.get("name", name),
            "display_name": preset.get("display_name", name),
            "assumption": True,
            "mode": "template",
            "seed": seed,
            "graph_stats": graph.stats,
            "personas": personas,
        }
        out_path = target_dir / f"{name}.personas.json"
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        written.append(out_path)
    return written


def plot_trait_histograms(
    preset_personas: dict[str, list[dict[str, Any]]],
    out_path: Path | None = None,
) -> Path:
    """Plot 6-trait histograms across crowd presets and save PNG (R1)."""
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    target = out_path or (DEFAULT_FIGURES_DIR / "trait_histograms.png")
    target.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(2, 3, figsize=(12, 6), sharey=True)
    axes_flat = axes.flatten()
    colors = ["#2563eb", "#16a34a", "#d97706"]

    for col, trait_name in enumerate(TRAIT_NAMES):
        ax = axes_flat[col]
        for idx, (preset_name, plist) in enumerate(preset_personas.items()):
            vals = [float(p["traits"][trait_name]) for p in plist]
            ax.hist(
                vals,
                bins=15,
                range=(0.0, 1.0),
                alpha=0.45,
                label=preset_name,
                color=colors[idx % len(colors)],
            )
        ax.set_title(trait_name)
        ax.set_xlim(0.0, 1.0)
        if col == 0:
            ax.legend(fontsize=8)

    fig.suptitle("SwarmFork Persona Trait Distributions (template/assumed, n=500 per preset)")
    fig.tight_layout()
    fig.savefig(target, dpi=120)
    plt.close(fig)
    return target
