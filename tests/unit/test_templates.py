"""Unit and schema tests for 30-event Template Library and selector (T2.1, SAD §7.4-7.5)."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from swarmfork.futures.templates import (
    event_polarity,
    load_templates,
    score_launch_move,
    select_template_events,
)

ROOT = Path(__file__).resolve().parents[2]
EVENT_SCHEMA = json.loads((ROOT / "contracts" / "event.schema.json").read_text(encoding="utf-8"))

ALL_TYPES = {
    "competitor",
    "media",
    "influencer",
    "regulator",
    "rumor",
    "early_adopter",
    "internal",
}


def test_template_library_has_30_valid_events_covering_all_types() -> None:
    """data/event_templates.json must have 30 schema-valid events covering all 7 types."""
    templates = load_templates()
    assert len(templates) == 30

    seen_names: set[str] = set()
    seen_types: set[str] = set()
    for ev in templates:
        jsonschema.validate(ev, EVENT_SCHEMA)
        assert ev["name"] not in seen_names
        seen_names.add(ev["name"])
        seen_types.add(ev["type"])
        assert 0.05 <= ev["magnitude"] <= 0.9

    assert seen_types == ALL_TYPES


def test_select_template_events_normalizes_and_enforces_diversity() -> None:
    """Selected 3-event sibling set sums to 1.0 and includes >=1 positive and >=1 negative."""
    events = select_template_events(
        move_text="Charge Rs 99/month for UPI transfers over Rs 5000",
        k=3,
        seed=42,
    )
    assert len(events) == 3
    for ev in events:
        jsonschema.validate(ev, EVENT_SCHEMA)

    prob_sum = sum(ev["probability"] for ev in events)
    assert abs(prob_sum - 1.0) < 1e-6

    polarities = [event_polarity(ev) for ev in events]
    assert any(p > 0 for p in polarities)
    assert any(p < 0 for p in polarities)


def test_select_template_events_is_deterministic_and_avoids_used_names() -> None:
    """Same inputs + seed give same events; used_names are excluded when possible."""
    e1 = select_template_events("Raise monthly price by 20%", k=3, seed=7)
    e2 = select_template_events("Raise monthly price by 20%", k=3, seed=7)
    assert e1 == e2

    used = {ev["name"] for ev in e1}
    e3 = select_template_events("Raise monthly price by 20%", used_names=used, k=3, seed=7)
    assert not (used & {ev["name"] for ev in e3})


def test_score_launch_move_returns_schema_valid_launch_event() -> None:
    """Launch move scorer outputs a valid root event dict for any plain-text move."""
    fee_ev = score_launch_move("Charge Rs 99/month fee for UPI transfers over Rs 5000")
    jsonschema.validate(fee_ev, EVENT_SCHEMA)
    assert fee_ev["impact"]["price_sens"] < 0.0

    free_ev = score_launch_move("Launch free loyalty reward tier for students")
    jsonschema.validate(free_ev, EVENT_SCHEMA)
    assert free_ev["impact"]["price_sens"] > 0.0
