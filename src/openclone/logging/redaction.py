"""Secret Redaction Engine.

Centralized regexes and deep data sanitization for OpenClone logging and diagnostics.
Guarantees immutability of caller data via copy-on-clean.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple

# Comprehensive secret patterns covering major cloud, VCS, and AI platforms
# Specific token formats are matched first, followed by generic keyword-value pairs
REDACTIONS: List[Tuple[re.Pattern, str]] = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "[REDACTED-AWS-KEY]"),
    (re.compile(r"ghp_[A-Za-z0-9]{36}"), "[REDACTED-GITHUB-TOKEN]"),
    (re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "[REDACTED-API-KEY]"),
    (re.compile(r"AIza[0-9A-Za-z-_]{35}"), "[REDACTED-GOOGLE-KEY]"),
    (re.compile(r"xox[baprs]-[0-9a-zA-Z]{10,48}"), "[REDACTED-SLACK-TOKEN]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "[REDACTED-PRIVATE-KEY-HEADER]"),
    (re.compile(r"(?i)\b(api[_-]?key|secret[_-]?key|secret|token|passw(?:or)?d|bearer|authorization)\b(\s*[=:]\s*)(?!\[REDACTED)[^\s'\"]+"), r"\1\2[REDACTED]"),
]


def redact(text: str) -> str:
    """Sanitize secrets and credentials from a string."""
    if not isinstance(text, str):
        return text
    sanitized = text
    for pattern, replacement in REDACTIONS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


def sanitize_data(data: Any, max_depth: int = 10) -> Any:
    """Recursively sanitize nested dictionaries, lists, and tuples without mutating caller inputs.
    Non-serializable or complex objects are safely string-represented and redacted.
    """
    if max_depth <= 0:
        return "[MAX_DEPTH_EXCEEDED]"

    if isinstance(data, str):
        return redact(data)
    elif isinstance(data, dict):
        return {k: sanitize_data(v, max_depth - 1) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_data(item, max_depth - 1) for item in data]
    elif isinstance(data, tuple):
        return tuple(sanitize_data(item, max_depth - 1) for item in data)
    elif isinstance(data, set):
        return {sanitize_data(item, max_depth - 1) for item in data}
    elif isinstance(data, (int, float, bool)) or data is None:
        return data
    elif isinstance(data, BaseException):
        try:
            return redact(f"[{type(data).__name__}: {str(data)}]")
        except Exception:
            return f"[{type(data).__name__}]"
    else:
        try:
            return redact(repr(data))
        except Exception:
            return f"[{type(data).__name__}: unrepresentable]"
