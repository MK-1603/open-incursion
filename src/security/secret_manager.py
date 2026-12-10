"""Secret & Credential Management (C13).

Enforces environment-first secret loading, secret redaction in logs/dicts,
and static scanning for accidentally hardcoded credentials.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional


class SecretSecurityError(PermissionError):
    """Raised when a required secret is missing or hardcoded secrets are detected."""


class SecretManager:
    """Manages secrets safely without storing raw values in source or logs."""

    _SECRET_KEY_NAMES = ("password", "secret", "token", "api_key", "apikey", "private_key", "credential")
    _SECRET_VALUE_PATTERNS = (
        re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
        re.compile(r"ghp_[A-Za-z0-9]{20,}"),
        re.compile(r"AKIA[0-9A-Z]{16}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    )

    def __init__(self, env: Optional[Mapping[str, str]] = None):
        self._env = env if env is not None else os.environ

    def get_secret(self, name: str, *, required: bool = False) -> Optional[str]:
        """Fetch a secret from environment variables only."""
        val = self._env.get(name)
        if required and not val:
            raise SecretSecurityError(f"Required secret {name!r} is not configured in environment.")
        return val

    @classmethod
    def redact_text(cls, text: str) -> str:
        """Redact known secret token patterns from free-form text."""
        out = text
        for pat in cls._SECRET_VALUE_PATTERNS:
            out = pat.sub("[REDACTED]", out)
        return out

    @classmethod
    def redact_dict(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Recursively redact sensitive keys and token patterns in dictionaries."""
        sanitized: Dict[str, Any] = {}
        for k, v in data.items():
            lower_k = str(k).lower()
            if any(marker in lower_k for marker in cls._SECRET_KEY_NAMES):
                sanitized[k] = "[REDACTED]"
            elif isinstance(v, dict):
                sanitized[k] = cls.redact_dict(v)
            elif isinstance(v, str):
                sanitized[k] = cls.redact_text(v)
            else:
                sanitized[k] = v
        return sanitized

    @classmethod
    def scan_text_for_secrets(cls, text: str) -> List[str]:
        """Return pattern descriptions for any hardcoded secret patterns found."""
        hits: List[str] = []
        for pat in cls._SECRET_VALUE_PATTERNS:
            if pat.search(text):
                hits.append(pat.pattern)
        return hits

    @classmethod
    def scan_directory(cls, root: Path, extensions: tuple[str, ...] = (".py", ".json", ".yml", ".yaml", ".env")) -> List[Dict[str, str]]:
        """Scan files in a directory for accidental secret literals."""
        findings: List[Dict[str, str]] = []
        if not root.exists():
            return findings
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in extensions:
                continue
            if any(part in {".git", "__pycache__", ".venv", "node_modules", "tests"} for part in path.parts):
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for hit in cls.scan_text_for_secrets(content):
                findings.append({"file": str(path), "pattern": hit})
        return findings
