"""Sliding-Window Rate Limiter & Abuse Protection (C07).

Thread-safe in-memory sliding-window rate limiter with per-key quotas
and deterministic clock injection for testing.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, Optional


class RateLimitExceededError(PermissionError):
    """Raised when a caller exceeds the configured rate limit."""


@dataclass(frozen=True)
class RateLimitResult:
    """Outcome of a rate limit check."""

    allowed: bool
    remaining: int
    limit: int
    retry_after_seconds: int


class SlidingWindowRateLimiter:
    """Thread-safe sliding window rate limiter."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60):
        self.max_requests = max(1, int(max_requests))
        self.window_seconds = max(1, int(window_seconds))
        self._buckets: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, now: Optional[float] = None) -> RateLimitResult:
        """Record a request if within quota, or return retry-after when exceeded."""
        if not key:
            key = "anonymous"
        ts = time.monotonic() if now is None else float(now)
        cutoff = ts - self.window_seconds

        with self._lock:
            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                retry_after = max(1, int(self.window_seconds - (ts - bucket[0])) + 1)
                return RateLimitResult(
                    allowed=False,
                    remaining=0,
                    limit=self.max_requests,
                    retry_after_seconds=retry_after,
                )
            bucket.append(ts)
            return RateLimitResult(
                allowed=True,
                remaining=self.max_requests - len(bucket),
                limit=self.max_requests,
                retry_after_seconds=0,
            )

    def require(self, key: str, now: Optional[float] = None) -> RateLimitResult:
        """Like `check`, but raises `RateLimitExceededError` when blocked."""
        res = self.check(key, now=now)
        if not res.allowed:
            raise RateLimitExceededError(
                f"Rate limit exceeded for {key!r}; retry after {res.retry_after_seconds}s."
            )
        return res
