"""Loop Engineering execution budget tracking and enforcement."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

from src.openclone.loop.retry_policy import TerminalState


@dataclass
class BudgetConfig:
    """Execution limits for a single Loop Engineering run."""
    max_attempts: int = 3
    max_tokens: int = 128_000
    max_duration_seconds: float = 300.0
    max_tool_calls: int = 50
    max_context_tokens: int = 64_000


class BudgetManager:
    """Tracks attempts, tokens, elapsed time, tool calls, and context utilization."""

    def __init__(self, config: Optional[BudgetConfig] = None):
        self.config = config or BudgetConfig()
        self.start_time = time.monotonic()
        self.attempts_used: int = 0
        self.tokens_used: int = 0
        self.tool_calls_used: int = 0
        self.context_tokens_used: int = 0
        self.api_calls_used: int = 0

    @property
    def elapsed_seconds(self) -> float:
        return max(0.0, time.monotonic() - self.start_time)

    def record_attempt(self, tokens: int = 0, tool_calls: int = 1, api_calls: int = 0) -> None:
        self.attempts_used += 1
        self.tokens_used += max(0, tokens)
        self.tool_calls_used += max(0, tool_calls)
        self.api_calls_used += max(0, api_calls)

    def record_context(self, context_tokens: int) -> None:
        self.context_tokens_used = max(0, context_tokens)

    def check_limits(self) -> Optional[TerminalState]:
        """Return TIMEOUT or BUDGET_EXCEEDED if any budget is exhausted; else None."""
        if self.elapsed_seconds > self.config.max_duration_seconds:
            return TerminalState.TIMEOUT
        if self.attempts_used > self.config.max_attempts:
            return TerminalState.BUDGET_EXCEEDED
        if self.tokens_used > self.config.max_tokens:
            return TerminalState.BUDGET_EXCEEDED
        if self.tool_calls_used > self.config.max_tool_calls:
            return TerminalState.BUDGET_EXCEEDED
        if self.context_tokens_used > self.config.max_context_tokens:
            return TerminalState.BUDGET_EXCEEDED
        return None

    def snapshot(self) -> Dict[str, Any]:
        return {
            "attempts_used": self.attempts_used,
            "max_attempts": self.config.max_attempts,
            "tokens_used": self.tokens_used,
            "max_tokens": self.config.max_tokens,
            "tool_calls_used": self.tool_calls_used,
            "max_tool_calls": self.config.max_tool_calls,
            "context_tokens_used": self.context_tokens_used,
            "max_context_tokens": self.config.max_context_tokens,
            "api_calls_used": self.api_calls_used,
            "elapsed_seconds": round(self.elapsed_seconds, 4),
            "max_duration_seconds": self.config.max_duration_seconds,
        }
