"""Input Validation & Sanitization (C06).

Rejects null bytes, control characters, XSS payloads, SQL injection probes,
path traversal sequences, and shell command injection characters.
"""
from __future__ import annotations

import html
import re
from typing import Optional


class InputValidationError(ValueError):
    """Raised when untrusted input fails security validation."""


class InputValidator:
    """Strict input validation and sanitization."""

    _XSS_RE = re.compile(r"(<\s*script\b|javascript:|on\w+\s*=|<\s*iframe\b)", re.IGNORECASE)
    _SQLI_RE = re.compile(
        r"(\bUNION\s+(ALL\s+)?SELECT\b|;\s*(DROP|DELETE|INSERT|UPDATE|ALTER)\b|\bOR\s+1\s*=\s*1\b)",
        re.IGNORECASE,
    )
    _TRAVERSAL_RE = re.compile(r"(\.\./|\.\.\\|%2e%2e)", re.IGNORECASE)
    _CMD_INJ_RE = re.compile(r"(\$\([^)]*\)|`[^`]*`|;\s*(?:rm|cat|curl|wget|powershell|cmd)\b)", re.IGNORECASE)

    @classmethod
    def sanitize_text(cls, value: str, *, max_length: int = 4096, escape_html: bool = False) -> str:
        """Strip null bytes/control chars, enforce length, and optionally HTML-escape."""
        if not isinstance(value, str):
            raise InputValidationError("Expected string input.")
        if "\x00" in value:
            raise InputValidationError("Null byte detected in input.")
        cleaned = "".join(ch for ch in value if ch in ("\n", "\r", "\t") or ord(ch) >= 32)
        if len(cleaned) > max_length:
            raise InputValidationError(f"Input exceeds max length of {max_length}.")
        return html.escape(cleaned, quote=True) if escape_html else cleaned

    @classmethod
    def validate_safe_string(
        cls,
        value: str,
        *,
        field_name: str = "input",
        max_length: int = 1024,
        allow_newlines: bool = False,
    ) -> str:
        """Validate that a string contains no XSS, SQLi, traversal, or command injection."""
        cleaned = cls.sanitize_text(value, max_length=max_length)
        if not allow_newlines and ("\n" in cleaned or "\r" in cleaned):
            raise InputValidationError(f"Field {field_name!r} must not contain newlines.")
        for pattern, label in (
            (cls._XSS_RE, "XSS payload"),
            (cls._SQLI_RE, "SQL injection pattern"),
            (cls._TRAVERSAL_RE, "path traversal sequence"),
            (cls._CMD_INJ_RE, "command injection pattern"),
        ):
            if pattern.search(cleaned):
                raise InputValidationError(f"Rejected {label} in field {field_name!r}.")
        return cleaned

    @staticmethod
    def validate_identifier(value: str, *, pattern: Optional[str] = None) -> str:
        """Validate an identifier (slug/ID) against a strict allowlist regex."""
        regex = re.compile(pattern or r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$")
        if not value or not regex.match(value):
            raise InputValidationError(f"Invalid identifier: {value!r}")
        return value
