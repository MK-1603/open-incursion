"""Data models and security helpers for OpenClone Antigravity Integrations Bridge."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import re
from typing import Any, Dict, List, Optional


class BridgeStatus(str, Enum):
    DISCOVERED = "DISCOVERED"
    INSTALLED = "INSTALLED"
    CONFIGURED = "CONFIGURED"
    OPERATIONAL = "OPERATIONAL"
    DEGRADED = "DEGRADED"
    FAILED = "FAILED"
    NOT_AVAILABLE = "NOT_AVAILABLE"


class WorkflowTaskKind(str, Enum):
    BACKEND = "backend"
    UI = "ui"
    CODE_REVIEW = "code_review"
    DOCUMENTATION = "documentation"
    PLANNING = "planning"
    GENERAL = "general"


_SECRET_PATTERNS = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]{10,}", re.IGNORECASE),
    re.compile(r"((?:api_key|secret|token|password)\s*[:=]\s*['\"]?)[A-Za-z0-9._\-]{6,}", re.IGNORECASE),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}\b"),
]


def redact_sensitive_text(text: str) -> str:
    """Scrub API keys, bearer tokens, and secret assignments before logging or storing."""
    cleaned = text
    for pat in _SECRET_PATTERNS:
        if pat.groups >= 1:
            cleaned = pat.sub(r"\1[REDACTED]", cleaned)
        else:
            cleaned = pat.sub("[REDACTED]", cleaned)
    return cleaned


@dataclass
class BridgeHealthReport:
    integration_id: str
    status: BridgeStatus
    version: str
    authenticated: bool
    plugin_installed: bool
    system_of_record: str
    details: str
    fallback_available: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "integration_id": self.integration_id,
            "status": self.status.value,
            "version": self.version,
            "authenticated": self.authenticated,
            "plugin_installed": self.plugin_installed,
            "system_of_record": self.system_of_record,
            "details": redact_sensitive_text(self.details),
            "fallback_available": self.fallback_available,
        }


@dataclass
class StageHandoffRecord:
    stage_name: str
    integration_id: str
    status: str  # EXECUTED, FALLBACK, SKIPPED, FAILED
    output_summary: str
    fallback_used: Optional[str] = None
    artifacts: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage_name": self.stage_name,
            "integration_id": self.integration_id,
            "status": self.status,
            "output_summary": redact_sensitive_text(self.output_summary),
            "fallback_used": self.fallback_used,
            "artifacts": self.artifacts,
        }
