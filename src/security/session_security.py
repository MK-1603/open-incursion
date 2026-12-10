"""Session Security Management (C14).

Generates cryptographically random session IDs, enforces idle & absolute TTLs,
supports session rotation on privilege change, and emits hardened Set-Cookie attributes.
"""
from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass
from typing import Dict, Optional


class SessionError(PermissionError):
    """Raised when a session is missing, expired, or invalid."""


@dataclass
class SessionRecord:
    """Server-side session state."""

    session_id: str
    actor_id: str
    tenant_id: str
    role: str
    created_at: int
    last_seen_at: int
    expires_at: int


class SessionManager:
    """Manages server-side sessions with idle/absolute expiration and rotation."""

    def __init__(self, idle_ttl_seconds: int = 1800, absolute_ttl_seconds: int = 28800):
        self.idle_ttl_seconds = max(60, int(idle_ttl_seconds))
        self.absolute_ttl_seconds = max(self.idle_ttl_seconds, int(absolute_ttl_seconds))
        self._sessions: Dict[str, SessionRecord] = {}
        self._lock = threading.Lock()

    def create_session(self, actor_id: str, tenant_id: str, role: str, *, now: Optional[int] = None) -> SessionRecord:
        """Create a new high-entropy session."""
        ts = int(time.time()) if now is None else int(now)
        sid = secrets.token_urlsafe(32)
        rec = SessionRecord(
            session_id=sid,
            actor_id=actor_id,
            tenant_id=tenant_id,
            role=role,
            created_at=ts,
            last_seen_at=ts,
            expires_at=ts + self.absolute_ttl_seconds,
        )
        with self._lock:
            self._sessions[sid] = rec
        return rec

    def validate_session(self, session_id: str, *, now: Optional[int] = None) -> SessionRecord:
        """Validate session existence, absolute TTL, and idle TTL, updating last_seen_at."""
        ts = int(time.time()) if now is None else int(now)
        with self._lock:
            rec = self._sessions.get(session_id)
            if rec is None:
                raise SessionError("Session not found.")
            if ts >= rec.expires_at or (ts - rec.last_seen_at) >= self.idle_ttl_seconds:
                del self._sessions[session_id]
                raise SessionError("Session expired.")
            rec.last_seen_at = ts
            return rec

    def rotate_session(self, old_session_id: str, *, now: Optional[int] = None) -> SessionRecord:
        """Invalidate old session ID and issue a fresh one (prevents session fixation)."""
        rec = self.validate_session(old_session_id, now=now)
        self.invalidate_session(old_session_id)
        return self.create_session(rec.actor_id, rec.tenant_id, rec.role, now=now)

    def invalidate_session(self, session_id: str) -> None:
        """Delete a session immediately."""
        with self._lock:
            self._sessions.pop(session_id, None)

    @staticmethod
    def build_cookie_header(session_id: str, *, max_age: int = 1800, secure: bool = True) -> str:
        """Format a hardened Set-Cookie header value."""
        parts = [
            f"oi_session={session_id}",
            f"Max-Age={max_age}",
            "Path=/",
            "HttpOnly",
            "SameSite=Strict",
        ]
        if secure:
            parts.append("Secure")
        return "; ".join(parts)
