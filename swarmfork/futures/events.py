"""Schema-validated event generator with retries, diversity check, and fallback (SAD §7.4)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from swarmfork.futures.templates import (
    event_polarity,
    normalize_sibling_events,
    select_template_events,
)
from swarmfork.llm.adapter import LLMAdapter

EventType = Literal[
    "competitor",
    "media",
    "influencer",
    "regulator",
    "rumor",
    "early_adopter",
    "internal",
]


class ImpactSchema(BaseModel):
    """6-dimensional trait impact vector in [-1, 1]."""

    model_config = ConfigDict(extra="forbid")

    price_sens: float = Field(ge=-1.0, le=1.0)
    tech_savvy: float = Field(ge=-1.0, le=1.0)
    risk_tol: float = Field(ge=-1.0, le=1.0)
    loyalty: float = Field(ge=-1.0, le=1.0)
    influence: float = Field(ge=-1.0, le=1.0)
    media_exposure: float = Field(ge=-1.0, le=1.0)


class EventSchema(BaseModel):
    """Strict Pydantic schema matching ``contracts/event.schema.json``."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=60)
    type: EventType
    description: str = Field(min_length=1, max_length=240)
    probability: float = Field(ge=0.0, le=1.0)
    magnitude: float = Field(ge=0.0, le=1.0)
    impact: ImpactSchema


@dataclass
class EventGenResult:
    """Result returned by ``generate_events()`` (never raises)."""

    events: list[dict[str, Any]]
    mode: str
    degraded: bool
    reason: str | None = None
    attempts: int = 0


def _strip_code_fence(text: str) -> str:
    cleaned = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1) if match else cleaned


def _parse_and_validate(raw_text: str, k: int) -> list[dict[str, Any]]:
    cleaned = _strip_code_fence(raw_text)
    parsed = json.loads(cleaned)
    if isinstance(parsed, dict) and "events" in parsed:
        parsed = parsed["events"]
    if not isinstance(parsed, list) or len(parsed) < k:
        raise ValueError(f"Expected a JSON array of at least {k} events")

    validated: list[dict[str, Any]] = []
    for item in parsed[:k]:
        if not isinstance(item, dict):
            raise ValueError("Each event entry must be a JSON object")
        model = EventSchema.model_validate(item)
        validated.append(model.model_dump())
    return validated


def _enforce_diversity(
    events: list[dict[str, Any]],
    move_text: str,
    used_names: set[str],
    seed: int,
) -> list[dict[str, Any]]:
    """Ensure sibling events contain at least one positive and one negative event."""
    if len(events) < 2:
        return events
    pols = [event_polarity(ev) for ev in events]
    has_pos = any(p > 0 for p in pols)
    has_neg = any(p < 0 for p in pols)
    if has_pos and has_neg:
        return events

    current_names = used_names | {ev["name"] for ev in events}
    pool = select_template_events(move_text, used_names=current_names, k=10, seed=seed)
    out = list(events)
    if not has_neg:
        alt = next((ev for ev in pool if event_polarity(ev) < 0), None)
        if alt is not None:
            out[-1] = alt
    elif not has_pos:
        alt = next((ev for ev in pool if event_polarity(ev) > 0), None)
        if alt is not None:
            out[-1] = alt
    return out


def generate_events(
    move_text: str,
    *,
    path_events: list[dict[str, Any]] | None = None,
    adapter: LLMAdapter | None = None,
    k: int = 3,
    retries: int = 2,
    seed: int = 42,
) -> EventGenResult:
    """Generate ``k`` schema-valid sibling events with retry and template fallback."""
    used = {ev["name"] for ev in (path_events or [])}
    if adapter is None or adapter.mode == "off":
        tpl = select_template_events(move_text, used_names=used, k=k, seed=seed)
        return EventGenResult(events=tpl, mode="template", degraded=False, reason=None, attempts=0)

    path_summary = ", ".join(ev["name"] for ev in (path_events or [])) or "launch"
    base_prompt = (
        f"Move: {move_text}\nPath so far: {path_summary}\n"
        f"Return JSON array of {k} plausible next events matching event.schema.json."
    )

    last_error = "unknown_error"
    prompt = base_prompt
    total_attempts = max(1, retries + 1)

    for attempt in range(1, total_attempts + 1):
        res = adapter.complete(prompt, system="SwarmFork event generator", schema_name="event")
        if res.text is None:
            last_error = res.reason or "empty_llm_response"
            break
        try:
            events = _parse_and_validate(res.text, k)
            events = _enforce_diversity(events, move_text, used, seed)
            events = normalize_sibling_events(events)
            return EventGenResult(
                events=events,
                mode=res.mode,
                degraded=False,
                reason=None,
                attempts=attempt,
            )
        except (json.JSONDecodeError, ValidationError, ValueError, TypeError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            prompt = (
                f"{base_prompt}\nPrevious output failed validation with error: {last_error}\n"
                "Fix the JSON strictly and return only the JSON array."
            )

    fallback = select_template_events(move_text, used_names=used, k=k, seed=seed)
    return EventGenResult(
        events=fallback,
        mode="template",
        degraded=True,
        reason=f"event_gen_fallback:{last_error[:80]}",
        attempts=total_attempts,
    )
