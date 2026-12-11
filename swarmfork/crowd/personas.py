"""Seeded synthetic persona generator for SwarmFork (SAD §7.1)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import yaml

TRAIT_NAMES: list[str] = [
    "price_sens",
    "tech_savvy",
    "risk_tol",
    "loyalty",
    "influence",
    "media_exposure",
]

TRAIT_LABELS: dict[str, str] = {
    "price_sens": "price sensitivity",
    "tech_savvy": "tech savviness",
    "risk_tol": "risk tolerance",
    "loyalty": "brand loyalty",
    "influence": "social influence",
    "media_exposure": "media exposure",
}

DEFAULT_PRESETS_DIR = Path(__file__).resolve().parents[2] / "data" / "presets"

_FALLBACK_TECH: dict[str, Any] = {
    "name": "tech",
    "display_name": "Tech Consumers",
    "assumption": True,
    "initial_stance": {"mean": 0.30, "std": 0.25},
    "traits": {t: {"alpha": 2.5, "beta": 2.5} for t in TRAIT_NAMES},
    "segments": [
        {"name": "early_adopter", "weight": 0.35, "age_band": "22-34", "trait_shifts": {}},
        {"name": "everyday_prosumer", "weight": 0.45, "age_band": "25-44", "trait_shifts": {}},
        {"name": "bargain_switcher", "weight": 0.20, "age_band": "18-35", "trait_shifts": {}},
    ],
}


def load_preset(
    name: str,
    presets_dir: Path | None = None,
) -> dict[str, Any]:
    """Load a crowd preset YAML by name, falling back to ``tech`` on error."""
    base = presets_dir or DEFAULT_PRESETS_DIR
    clean = (name or "tech").strip().lower()
    target = base / f"{clean}.yaml"
    degraded = False
    reason: str | None = None

    if not target.is_file():
        degraded = True
        reason = f"unknown_preset:{clean}"
        target = base / "tech.yaml"

    if target.is_file():
        try:
            data = yaml.safe_load(target.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "traits" in data and "segments" in data:
                data["degraded"] = degraded
                data["degraded_reason"] = reason
                return data
        except Exception as exc:
            degraded = True
            reason = f"preset_load_error:{type(exc).__name__}"

    fallback = dict(_FALLBACK_TECH)
    fallback["degraded"] = True
    fallback["degraded_reason"] = reason or "hardcoded_tech_fallback"
    return fallback


def _build_template_bio(
    segment_name: str,
    age_band: str,
    traits: dict[str, float],
) -> str:
    """Create a deterministic template bio from segment, age band, and top 2 traits."""
    ranked = sorted(traits.items(), key=lambda kv: (-kv[1], kv[0]))
    top1 = TRAIT_LABELS.get(ranked[0][0], ranked[0][0])
    top2 = TRAIT_LABELS.get(ranked[1][0], ranked[1][0])
    seg_pretty = segment_name.replace("_", " ")
    return f"Age {age_band} {seg_pretty}; high {top1} and {top2}."


def generate_personas(
    preset: dict[str, Any],
    n: int = 500,
    seed: int = 42,
) -> list[dict[str, Any]]:
    """Generate ``n`` seeded synthetic personas from a crowd preset definition."""
    rng = np.random.default_rng(seed)
    segments = preset.get("segments") or _FALLBACK_TECH["segments"]
    weights = np.array([float(s.get("weight", 1.0)) for s in segments], dtype=np.float64)
    weights = weights / weights.sum()

    seg_indices = rng.choice(len(segments), size=n, p=weights)
    trait_cfg = preset.get("traits") or _FALLBACK_TECH["traits"]

    # Sample base trait matrix (n x 6) from per-trait Beta distributions.
    matrix = np.zeros((n, len(TRAIT_NAMES)), dtype=np.float64)
    for col, trait_name in enumerate(TRAIT_NAMES):
        params = trait_cfg.get(trait_name, {"alpha": 2.5, "beta": 2.5})
        alpha = max(0.1, float(params.get("alpha", 2.5)))
        beta = max(0.1, float(params.get("beta", 2.5)))
        matrix[:, col] = rng.beta(alpha, beta, size=n)

    # Apply documented segment shifts and clamp to [0, 1].
    for row_idx, seg_idx in enumerate(seg_indices):
        shifts = segments[int(seg_idx)].get("trait_shifts") or {}
        for col, trait_name in enumerate(TRAIT_NAMES):
            if trait_name in shifts:
                matrix[row_idx, col] += float(shifts[trait_name])
    matrix = np.clip(matrix, 0.0, 1.0)

    stance_cfg = preset.get("initial_stance") or {"mean": 0.30, "std": 0.25}
    s_mean = float(stance_cfg.get("mean", 0.30))
    s_std = max(0.01, float(stance_cfg.get("std", 0.25)))
    stances = np.clip(rng.normal(s_mean, s_std, size=n), -1.0, 1.0)

    personas: list[dict[str, Any]] = []
    for idx in range(n):
        seg = segments[int(seg_indices[idx])]
        seg_name = str(seg.get("name", "general"))
        age_band = str(seg.get("age_band", "25-40"))
        traits = {
            trait_name: round(float(matrix[idx, col]), 4)
            for col, trait_name in enumerate(TRAIT_NAMES)
        }
        personas.append(
            {
                "id": idx,
                "segment": seg_name,
                "bio": _build_template_bio(seg_name, age_band, traits),
                "traits": traits,
                "xy": [0.0, 0.0],
                "initial_stance": round(float(stances[idx]), 4),
                "is_influencer": False,
            }
        )
    return personas


def personas_to_arrays(personas: list[dict[str, Any]]) -> tuple[np.ndarray, np.ndarray]:
    """Extract ``(traits_matrix[n, 6], initial_stance[n])`` as NumPy float64 arrays."""
    n = len(personas)
    traits = np.zeros((n, len(TRAIT_NAMES)), dtype=np.float64)
    stances = np.zeros(n, dtype=np.float64)
    for i, p in enumerate(personas):
        t = p["traits"]
        for j, name in enumerate(TRAIT_NAMES):
            traits[i, j] = float(t[name])
        stances[i] = float(p["initial_stance"])
    return traits, stances
