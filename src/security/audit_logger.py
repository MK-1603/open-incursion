"""Tamper-Evident Security Audit Logger (C15).

Maintains a SHA-256 hash-chained audit ledger with automatic secret redaction
and optional JSONL persistence.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.security.secret_manager import SecretManager


class AuditTamperError(RuntimeError):
    """Raised when hash-chain verification detects tampering."""


class SecurityAuditLogger:
    """Hash-chained security audit event logger."""

    GENESIS_HASH = "0" * 64

    def __init__(self, log_path: Optional[Path] = None):
        self.log_path = log_path
        self._events: List[Dict[str, Any]] = []
        self._lock = threading.Lock()
        if self.log_path and self.log_path.exists():
            for line in self.log_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._events.append(json.loads(line))

    def _compute_hash(self, entry: Dict[str, Any]) -> str:
        payload = json.dumps(
            {k: v for k, v in entry.items() if k != "entry_hash"},
            sort_keys=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def log_event(
        self,
        event_type: str,
        actor_id: str,
        tenant_id: str,
        outcome: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Append a redacted, hash-chained security event."""
        with self._lock:
            prev_hash = self._events[-1]["entry_hash"] if self._events else self.GENESIS_HASH
            redacted = SecretManager.redact_dict(details or {})
            entry: Dict[str, Any] = {
                "seq": len(self._events) + 1,
                "ts": int(time.time()),
                "event_type": event_type,
                "actor_id": actor_id,
                "tenant_id": tenant_id,
                "outcome": outcome,
                "details": redacted,
                "prev_hash": prev_hash,
            }
            entry["entry_hash"] = self._compute_hash(entry)
            self._events.append(entry)
            if self.log_path:
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                with self.log_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(entry, sort_keys=True) + "\n")
            return dict(entry)

    def verify_chain(self) -> bool:
        """Verify that every event hash and prev_hash link is intact."""
        with self._lock:
            expected_prev = self.GENESIS_HASH
            for entry in self._events:
                if entry.get("prev_hash") != expected_prev:
                    raise AuditTamperError(f"Chain break at seq={entry.get('seq')}")
                if entry.get("entry_hash") != self._compute_hash(entry):
                    raise AuditTamperError(f"Hash mismatch at seq={entry.get('seq')}")
                expected_prev = entry["entry_hash"]
            return True

    def list_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Return recent audit events."""
        with self._lock:
            return [dict(e) for e in self._events[-limit:]]
