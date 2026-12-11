"""Token and USD cost meter with hard budget cap for SwarmFork."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class BudgetMeter:
    """Tracks cumulative LLM token usage and enforces ``max_usd``."""

    max_usd: float = 5.0
    calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0

    def can_spend(self) -> bool:
        """Return True if remaining budget allows another call."""
        return self.cost_usd < self.max_usd

    def record(self, tokens_in: int = 0, tokens_out: int = 0, cost_usd: float = 0.0) -> None:
        """Accumulate usage from one completed call."""
        self.calls += 1
        self.tokens_in += max(0, int(tokens_in))
        self.tokens_out += max(0, int(tokens_out))
        self.cost_usd += max(0.0, float(cost_usd))

    def snapshot(self) -> dict[str, float | int]:
        """Return a serializable summary for logs and bundles."""
        return {
            "calls": self.calls,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "cost_usd": round(self.cost_usd, 6),
            "max_usd": self.max_usd,
        }
