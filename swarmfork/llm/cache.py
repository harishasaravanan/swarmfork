"""Deterministic SHA-256 request-hash cache for SwarmFork LLM calls."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class RequestCache:
    """File-backed JSON cache keyed by request hash.

    Reads check ``read_dirs`` in order (for example ``cache/golden`` then
    ``cache/private``) and writes go to ``write_dir``.
    """

    def __init__(
        self,
        read_dirs: list[Path] | None = None,
        write_dir: Path | None = None,
    ) -> None:
        self.read_dirs = list(read_dirs) if read_dirs is not None else [
            Path("cache/golden"),
            Path("cache/private"),
        ]
        self.write_dir = write_dir if write_dir is not None else Path("cache/private")

    @staticmethod
    def make_key(
        prompt: str,
        system: str = "",
        model: str = "",
        schema_name: str = "",
    ) -> str:
        """Compute a deterministic SHA-256 digest for a prompt request."""
        payload = json.dumps(
            {
                "prompt": prompt,
                "system": system,
                "model": model,
                "schema_name": schema_name,
            },
            sort_keys=True,
            ensure_ascii=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def get(self, key: str) -> dict[str, Any] | None:
        """Return cached JSON dict for ``key``, or None on cache miss."""
        for directory in self.read_dirs:
            candidate = directory / f"{key}.json"
            if candidate.is_file():
                try:
                    return json.loads(candidate.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    return None
        return None

    def set(self, key: str, value: dict[str, Any]) -> Path:
        """Persist ``value`` under ``write_dir/<key>.json``."""
        self.write_dir.mkdir(parents=True, exist_ok=True)
        target = self.write_dir / f"{key}.json"
        target.write_text(json.dumps(value, indent=2, sort_keys=True), encoding="utf-8")
        return target
