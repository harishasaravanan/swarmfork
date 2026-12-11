"""30-event Template Library loader, keyword matcher, and diversity selector (SAD §7.4-7.5)."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import numpy as np

from swarmfork.crowd.personas import TRAIT_NAMES

DEFAULT_TEMPLATES_PATH = Path(__file__).resolve().parents[2] / "data" / "event_templates.json"

_HARDCODED_FALLBACK: list[dict[str, Any]] = [
    {
        "name": "Competitor launches zero-fee rival tier",
        "type": "competitor",
        "description": "A rival cuts fees to zero to attract price-sensitive switchers.",
        "probability": 0.4,
        "magnitude": 0.7,
        "impact": {t: -0.4 for t in TRAIT_NAMES},
    },
    {
        "name": "Early adopters praise faster rollout",
        "type": "early_adopter",
        "description": "Power users report faster speed and higher platform reliability.",
        "probability": 0.35,
        "magnitude": 0.55,
        "impact": {t: 0.4 for t in TRAIT_NAMES},
    },
    {
        "name": "Consumer media publishes critical expose",
        "type": "media",
        "description": "Press highlights user friction and triggers broader debate.",
        "probability": 0.25,
        "magnitude": 0.65,
        "impact": {t: -0.35 for t in TRAIT_NAMES},
    },
]

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "into", "is", "of", "on", "or", "over", "per", "the", "to", "with",
}


def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in _STOPWORDS}


def load_templates(path: Path | None = None) -> list[dict[str, Any]]:
    """Load the 30-event Template Library JSON with hardcoded fallback."""
    target = path or DEFAULT_TEMPLATES_PATH
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(data, list) and len(data) >= 3:
            return data
    except Exception:
        pass
    return copy.deepcopy(_HARDCODED_FALLBACK)


def event_polarity(event: dict[str, Any]) -> float:
    """Return signed sum of trait impacts (>0 beneficial, <0 adverse)."""
    impact = event.get("impact") or {}
    return float(sum(float(impact.get(t, 0.0)) for t in TRAIT_NAMES))


def normalize_sibling_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Clamp magnitudes to [0.05, 0.9] and normalize probabilities to sum to 1.0."""
    out = [copy.deepcopy(ev) for ev in events]
    raw_probs = np.array([max(1e-4, float(ev.get("probability", 0.33))) for ev in out])
    norm_probs = raw_probs / raw_probs.sum()
    for ev, p in zip(out, norm_probs):
        ev["probability"] = round(float(p), 6)
        ev["magnitude"] = round(float(np.clip(ev.get("magnitude", 0.5), 0.05, 0.9)), 4)
    # Adjust final entry by rounding remainder so exact sum == 1.0
    if out:
        diff = 1.0 - sum(ev["probability"] for ev in out[:-1])
        out[-1]["probability"] = round(float(np.clip(diff, 0.0, 1.0)), 6)
    return out


def select_template_events(
    move_text: str,
    *,
    used_names: set[str] | None = None,
    k: int = 3,
    seed: int = 42,
    templates: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Select ``k`` diverse, keyword-scored template events with normalized probabilities."""
    pool = templates or load_templates()
    used = used_names or set()
    candidates = [ev for ev in pool if ev["name"] not in used]
    if len(candidates) < k:
        candidates = list(pool)

    move_tokens = _tokenize(move_text)
    rng = np.random.default_rng(seed)

    scored: list[tuple[float, dict[str, Any]]] = []
    for ev in candidates:
        ev_tokens = _tokenize(f"{ev['name']} {ev['type']} {ev['description']}")
        overlap = len(move_tokens & ev_tokens)
        jitter = float(rng.uniform(0.0, 0.35))
        scored.append((overlap + jitter, ev))
    scored.sort(key=lambda pair: -pair[0])

    chosen: list[dict[str, Any]] = [pair[1] for pair in scored[:k]]

    # Enforce SAD §7.4 diversity: at least 1 positive and 1 negative event when k >= 2.
    if k >= 2:
        pols = [event_polarity(ev) for ev in chosen]
        chosen_names = {ev["name"] for ev in chosen}
        if not any(p < 0 for p in pols):
            neg_pool = [pair[1] for pair in scored if event_polarity(pair[1]) < 0]
            neg_alt = next((ev for ev in neg_pool if ev["name"] not in chosen_names), None)
            if neg_alt is not None:
                chosen[-1] = neg_alt
        elif not any(p > 0 for p in pols):
            pos_pool = [pair[1] for pair in scored if event_polarity(pair[1]) > 0]
            pos_alt = next((ev for ev in pos_pool if ev["name"] not in chosen_names), None)
            if pos_alt is not None:
                chosen[-1] = pos_alt

    return normalize_sibling_events(chosen)


def score_launch_move(move_text: str) -> dict[str, Any]:
    """Deterministically score a plain-text launch move into a schema-valid root event."""
    text = move_text.lower()
    impact = {
        "price_sens": -0.20,
        "tech_savvy": 0.15,
        "risk_tol": -0.10,
        "loyalty": -0.15,
        "influence": 0.0,
        "media_exposure": -0.10,
    }
    magnitude = 0.55

    # Price hikes, fees, restrictions -> sharp price_sens & loyalty hit
    if any(w in text for w in ("charge", "fee", "raise", "price", "hike", "tariff", "paid")):
        impact["price_sens"] -= 0.65
        impact["loyalty"] -= 0.30
        impact["media_exposure"] -= 0.25
        magnitude = 0.68

    if any(w in text for w in ("restrict", "limit", "ban", "block", "password", "split")):
        impact["risk_tol"] -= 0.35
        impact["loyalty"] -= 0.35
        impact["influence"] -= 0.25
        magnitude = max(magnitude, 0.70)

    # Free tiers, waivers, rewards -> positive reception
    if any(w in text for w in ("free", "waive", "reward", "exempt", "discount", "grandfather")):
        impact["price_sens"] += 0.85
        impact["loyalty"] += 0.65
        impact["media_exposure"] += 0.35
        impact["risk_tol"] += 0.25
        magnitude = 0.60

    if any(w in text for w in ("student", "campus", "upi", "ai", "app", "digital")):
        impact["tech_savvy"] += 0.25

    clamped_impact = {
        k: round(float(np.clip(v, -1.0, 1.0)), 4) for k, v in impact.items()
    }
    short_name = (move_text.strip() or "Proposed launch move")[:60]
    short_desc = f"Launch move evaluated: {move_text.strip()}"[:240]

    return {
        "name": short_name,
        "type": "internal",
        "description": short_desc,
        "probability": 1.0,
        "magnitude": round(float(np.clip(magnitude, 0.05, 0.9)), 4),
        "impact": clamped_impact,
    }
