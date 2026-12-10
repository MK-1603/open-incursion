"""API Security & Safe Error Sanitization (C05).

Validates HTTP methods, content types, payload sizes, and sanitizes
internal error details before returning responses to clients.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, Optional, Set


class ApiSecurityError(ValueError):
    """Raised when an API request violates structural security constraints."""


class ApiSecurityGuard:
    """Validates API requests and sanitizes error responses."""

    _PATH_RE = re.compile(r"([A-Za-z]:\\[^\s'\"]+|/(?:home|Users|var|etc|app|opt|srv|tmp)/[^\s'\"]+)")
    _SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{20,}|Bearer\s+[A-Za-z0-9._-]+)")

    def __init__(
        self,
        allowed_methods: Optional[Iterable[str]] = None,
        max_body_bytes: int = 1_048_576,
    ):
        self.allowed_methods: Set[str] = {m.upper() for m in (allowed_methods or {"GET", "POST", "PUT", "PATCH", "DELETE"})}
        self.max_body_bytes = max(1024, int(max_body_bytes))

    def validate_request(
        self,
        method: str,
        content_length: int = 0,
        content_type: Optional[str] = None,
    ) -> None:
        """Validate HTTP method, body size, and JSON content-type for mutating requests."""
        upper = (method or "").upper()
        if upper not in self.allowed_methods:
            raise ApiSecurityError(f"HTTP method {upper!r} is not allowed.")
        if content_length < 0 or content_length > self.max_body_bytes:
            raise ApiSecurityError(f"Payload size {content_length} exceeds limit of {self.max_body_bytes} bytes.")
        if upper in {"POST", "PUT", "PATCH"} and content_length > 0:
            if not content_type or "application/json" not in content_type.lower():
                raise ApiSecurityError("Mutating requests with a body must use application/json.")

    @classmethod
    def sanitize_error(cls, exc: Exception | str, status_code: int = 500) -> Dict[str, Any]:
        """Return a client-safe error payload without stack traces, paths, or secrets."""
        raw = str(exc)
        if status_code >= 500:
            return {
                "error": "internal_server_error",
                "message": "An internal error occurred.",
                "status": status_code,
            }
        cleaned = cls._PATH_RE.sub("[redacted-path]", raw)
        cleaned = cls._SECRET_RE.sub("[redacted-secret]", cleaned)
        return {
            "error": "request_rejected",
            "message": cleaned[:240],
            "status": status_code,
        }
