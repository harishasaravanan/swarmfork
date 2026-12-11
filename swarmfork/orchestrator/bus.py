"""Append-only JSONL event bus and subscriber dispatcher (SAD §7.12, D-09)."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

Subscriber = Callable[[dict[str, Any]], None]


class EventBus:
    """Writes every SwarmFork lifecycle event to ``events.jsonl`` and notifies subscribers."""

    def __init__(self, run_id: str, events_path: Path) -> None:
        self.run_id = run_id
        self.events_path = events_path
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        self._subscribers: list[Subscriber] = []

    def subscribe(self, fn: Subscriber) -> None:
        """Register an in-process listener (used by FastAPI WebSockets in P3)."""
        self._subscribers.append(fn)

    def emit(self, event_type: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        """Append one structured event record to ``events.jsonl`` and broadcast it."""
        record = {
            "type": event_type,
            "ts": datetime.now(timezone.utc).isoformat(),
            "run_id": self.run_id,
            "payload": payload or {},
        }
        with self.events_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, separators=(",", ":")) + "\n")

        for sub in list(self._subscribers):
            try:
                sub(record)
            except Exception:
                # Output guarantee: a slow/closed listener must never crash the run.
                pass
        return record
