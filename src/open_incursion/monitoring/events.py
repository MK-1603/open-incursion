"""Connection health snapshots and real-time SSE event publisher (MCP Doc 11)."""

from __future__ import annotations

import json
import queue
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from threading import RLock
from typing import Any

CONNECTION_STATUS_VOCABULARY: tuple[str, ...] = (
    "NOT_CONFIGURED",
    "PENDING_AUTH",
    "CONNECTED",
    "PARTIALLY_CONNECTED",
    "DEGRADED",
    "DISCONNECTED",
    "AUTH_FAILED",
    "PERMISSION_DENIED",
    "RATE_LIMITED",
    "PROVIDER_UNAVAILABLE",
    "PROTOCOL_ERROR",
    "CONFIGURATION_ERROR",
    "UNKNOWN",
    "STALE",
)

_SENSITIVE_KEY_MARKERS = ("token", "secret", "password", "authorization", "api_key", "credential")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_now_iso(dt: datetime | None = None) -> str:
    return (dt or _utc_now()).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso(ts: str) -> datetime | None:
    try:
        if ts.endswith("Z"):
            ts = ts[:-1] + "+00:00"
        return datetime.fromisoformat(ts)
    except ValueError:
        return None


def _sanitize_payload(value: Any) -> Any:
    """Recursively redact sensitive fields so secrets never leak to SSE or diagnostics."""
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for k, v in value.items():
            lower_key = str(k).lower()
            if any(marker in lower_key for marker in _SENSITIVE_KEY_MARKERS):
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = _sanitize_payload(v)
        return sanitized
    if isinstance(value, list):
        return [_sanitize_payload(item) for item in value]
    return value


@dataclass
class ConnectionHealth:
    """Multi-dimensional health snapshot for an MCP or AI provider connection."""

    connection_id: str
    connection_type: str = "mcp_server"
    status: str = "NOT_CONFIGURED"
    transport_status: str = "UNKNOWN"
    authentication_status: str = "NOT_CONFIGURED"
    protocol_status: str = "UNKNOWN"
    capability_status: str = "UNVERIFIED"
    provider_status: str = "UNKNOWN"
    permission_status: str = "UNKNOWN"
    recent_execution_status: str = "NONE"
    verified_capabilities: list[str] = field(default_factory=list)
    last_checked_at: str = field(default_factory=_utc_now_iso)
    last_success_at: str | None = None
    latency_ms: float | None = None
    status_source: str = "INITIAL_STATE"
    diagnostic_message: str = ""
    required_user_action: str | None = None
    credential_expiry: str | None = None
    stale_after_seconds: int = 300

    def is_stale(self, now: datetime | None = None) -> bool:
        if self.status == "NOT_CONFIGURED":
            return False
        checked = _parse_iso(self.last_checked_at)
        if checked is None:
            return True
        current = now or _utc_now()
        return (current - checked) > timedelta(seconds=self.stale_after_seconds)

    def effective_status(self, now: datetime | None = None) -> str:
        if self.status not in CONNECTION_STATUS_VOCABULARY:
            return "UNKNOWN"
        if self.is_stale(now):
            return "STALE"
        return self.status

    def to_dict(self, now: datetime | None = None) -> dict[str, Any]:
        eff = self.effective_status(now)
        return {
            "connection_id": self.connection_id,
            "connection_type": self.connection_type,
            "status": eff,
            "reported_status": self.status,
            "is_stale": eff == "STALE",
            "transport_status": self.transport_status,
            "authentication_status": self.authentication_status,
            "protocol_status": self.protocol_status,
            "capability_status": self.capability_status,
            "provider_status": self.provider_status,
            "permission_status": self.permission_status,
            "recent_execution_status": self.recent_execution_status,
            "verified_capabilities": list(self.verified_capabilities),
            "last_checked_at": self.last_checked_at,
            "last_success_at": self.last_success_at,
            "latency_ms": self.latency_ms,
            "status_source": self.status_source,
            "diagnostic_message": self.diagnostic_message,
            "required_user_action": self.required_user_action,
            "credential_expiry": self.credential_expiry,
        }


@dataclass(frozen=True)
class RealtimeEvent:
    """Normalized internal event published to SSE subscribers and audit streams."""

    event_id: str
    event_type: str
    source: str
    timestamp: str
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "source": self.source,
            "timestamp": self.timestamp,
            "payload": self.payload,
        }

    def to_sse(self) -> str:
        data = json.dumps(self.to_dict(), separators=(",", ":"))
        return f"id: {self.event_id}\nevent: {self.event_type}\ndata: {data}\n\n"


class RealtimeEventPublisher:
    """Thread-safe in-memory event bus and connection health store."""

    def __init__(self, history_limit: int = 200) -> None:
        self._lock = RLock()
        self._history: deque[RealtimeEvent] = deque(maxlen=history_limit)
        self._subscribers: list[queue.Queue[RealtimeEvent]] = []
        self._health: dict[str, ConnectionHealth] = {}

    def publish(
        self,
        event_type: str,
        source: str,
        payload: dict[str, Any] | None = None,
    ) -> RealtimeEvent:
        event = RealtimeEvent(
            event_id=uuid.uuid4().hex[:12],
            event_type=event_type,
            source=source,
            timestamp=_utc_now_iso(),
            payload=_sanitize_payload(payload or {}),
        )
        with self._lock:
            self._history.append(event)
            subscribers = list(self._subscribers)
        for sub_queue in subscribers:
            try:
                sub_queue.put_nowait(event)
            except queue.Full:
                # Drop oldest-by-skipping when a slow client falls behind
                pass
        return event

    def update_health(self, health: ConnectionHealth) -> ConnectionHealth:
        with self._lock:
            self._health[health.connection_id] = health
        self.publish(
            event_type="health.updated",
            source=health.connection_id,
            payload=health.to_dict(),
        )
        return health

    def get_health(self, connection_id: str) -> ConnectionHealth | None:
        with self._lock:
            return self._health.get(connection_id)

    def list_health(self) -> list[dict[str, Any]]:
        now = _utc_now()
        with self._lock:
            items = list(self._health.values())
        return [item.to_dict(now=now) for item in items]

    def subscribe(self, max_queue_size: int = 100) -> queue.Queue[RealtimeEvent]:
        sub_queue: queue.Queue[RealtimeEvent] = queue.Queue(maxsize=max_queue_size)
        with self._lock:
            self._subscribers.append(sub_queue)
        return sub_queue

    def unsubscribe(self, sub_queue: queue.Queue[RealtimeEvent]) -> None:
        with self._lock:
            if sub_queue in self._subscribers:
                self._subscribers.remove(sub_queue)

    def recent_events(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            items = list(self._history)[-max(1, limit) :]
        return [item.to_dict() for item in items]
