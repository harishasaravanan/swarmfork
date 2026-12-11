"""Offline-safe LLM adapter implementing the SwarmFork degrade ladder (SAD §4.3-4.4).

No API key is required and no networked LLM call is made by default. When
``mode`` is ``off`` (the default), or when no provider/cache hit is available,
``complete()`` returns a structured ``LLMResult`` with ``degraded=True`` and
never raises to callers.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from swarmfork.llm.cache import RequestCache
from swarmfork.llm.meter import BudgetMeter

LLMMode = Literal["live", "record", "replay", "off"]
ResultMode = Literal["live", "replay", "template", "scripted", "manual"]


@dataclass
class ProviderResponse:
    """Minimal response returned by a pluggable or fake LLM provider callable."""

    text: str
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0


ProviderFn = Callable[[str, str], ProviderResponse]


@dataclass
class LLMResult:
    """Structured output returned by ``LLMAdapter.complete()`` (never raises)."""

    text: str | None
    mode: ResultMode
    cached: bool
    degraded: bool
    reason: str | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0


def normalize_mode(raw_mode: str | bool | None) -> LLMMode:
    """Normalize config mode safely (YAML 1.1 parses unquoted ``off`` as False)."""
    if raw_mode is False or raw_mode is None:
        return "off"
    value = str(raw_mode).strip().lower()
    if value in ("live", "record", "replay", "off"):
        return value  # type: ignore[return-value]
    return "off"


class LLMAdapter:
    """Single-method LLM adapter with cache lookup, budget cap, and fallback."""

    def __init__(
        self,
        mode: str | bool = "off",
        model: str = "",
        cache: RequestCache | None = None,
        meter: BudgetMeter | None = None,
        provider: ProviderFn | None = None,
    ) -> None:
        self.mode: LLMMode = normalize_mode(mode)
        self.model = model
        self.cache = cache or RequestCache()
        self.meter = meter or BudgetMeter()
        self.provider = provider

    def complete(
        self,
        prompt: str,
        *,
        system: str = "",
        schema_name: str = "",
    ) -> LLMResult:
        """Resolve a prompt through cache/provider and degrade cleanly on any miss/error."""
        if self.mode == "off":
            return LLMResult(
                text=None,
                mode="template",
                cached=False,
                degraded=True,
                reason="llm_mode_off",
            )

        key = RequestCache.make_key(
            prompt=prompt,
            system=system,
            model=self.model,
            schema_name=schema_name,
        )

        # In replay or live mode, check the request-hash cache first.
        if self.mode in ("replay", "live"):
            hit = self.cache.get(key)
            if hit is not None and isinstance(hit.get("text"), str):
                return LLMResult(
                    text=hit["text"],
                    mode="replay",
                    cached=True,
                    degraded=False,
                    reason=None,
                    tokens_in=int(hit.get("tokens_in", 0)),
                    tokens_out=int(hit.get("tokens_out", 0)),
                    cost_usd=float(hit.get("cost_usd", 0.0)),
                )
            if self.mode == "replay":
                return LLMResult(
                    text=None,
                    mode="template",
                    cached=False,
                    degraded=True,
                    reason="cache_miss",
                )

        # Live or record mode: verify budget and provider exist before calling.
        if not self.meter.can_spend():
            return LLMResult(
                text=None,
                mode="template",
                cached=False,
                degraded=True,
                reason="budget_exhausted",
            )

        if self.provider is None:
            return LLMResult(
                text=None,
                mode="template",
                cached=False,
                degraded=True,
                reason="no_provider_configured",
            )

        try:
            resp = self.provider(prompt, system)
        except Exception as exc:
            return LLMResult(
                text=None,
                mode="template",
                cached=False,
                degraded=True,
                reason=f"provider_error: {type(exc).__name__}",
            )

        self.meter.record(
            tokens_in=resp.tokens_in,
            tokens_out=resp.tokens_out,
            cost_usd=resp.cost_usd,
        )
        self.cache.set(
            key,
            {
                "text": resp.text,
                "tokens_in": resp.tokens_in,
                "tokens_out": resp.tokens_out,
                "cost_usd": resp.cost_usd,
                "model": self.model,
                "schema_name": schema_name,
            },
        )
        return LLMResult(
            text=resp.text,
            mode="live",
            cached=False,
            degraded=False,
            reason=None,
            tokens_in=resp.tokens_in,
            tokens_out=resp.tokens_out,
            cost_usd=resp.cost_usd,
        )
