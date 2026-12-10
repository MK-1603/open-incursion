"""Security Monitoring & Anomaly Detection (C18).

Tracks security events (failed auth, cross-tenant probes, rate-limit hits,
SSRF/SQLi attempts) and raises alerts when thresholds are exceeded.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class SecurityAlert:
    """Raised security anomaly alert."""

    alert_type: str
    severity: str
    actor_id: str
    count: int
    message: str
    timestamp: int


class SecurityMonitor:
    """In-memory security telemetry and anomaly detector."""

    def __init__(self, auth_fail_threshold: int = 5):
        self.auth_fail_threshold = max(2, int(auth_fail_threshold))
        self._counters: Dict[str, int] = defaultdict(int)
        self._actor_auth_fails: Dict[str, int] = defaultdict(int)
        self._alerts: List[SecurityAlert] = []
        self._lock = threading.Lock()

    def record_event(self, event_type: str, actor_id: str = "anonymous", severity: str = "info") -> OptionalAlertList:
        """Record a security event and trigger alerts if thresholds are breached."""
        now = int(time.time())
        with self._lock:
            self._counters[event_type] += 1
            if event_type == "auth_failure":
                self._actor_auth_fails[actor_id] += 1
                if self._actor_auth_fails[actor_id] >= self.auth_fail_threshold:
                    self._alerts.append(
                        SecurityAlert(
                            alert_type="brute_force_suspected",
                            severity="high",
                            actor_id=actor_id,
                            count=self._actor_auth_fails[actor_id],
                            message=f"Actor {actor_id!r} exceeded {self.auth_fail_threshold} auth failures.",
                            timestamp=now,
                        )
                    )
            elif event_type in {"cross_tenant_probe", "ssrf_blocked", "sqli_blocked", "tamper_detected"}:
                self._alerts.append(
                    SecurityAlert(
                        alert_type=event_type,
                        severity="critical" if event_type == "tamper_detected" else "high",
                        actor_id=actor_id,
                        count=self._counters[event_type],
                        message=f"Security boundary triggered: {event_type} by {actor_id!r}.",
                        timestamp=now,
                    )
                )
            return list(self._alerts)

    def summary(self) -> Dict[str, Any]:
        """Return monitoring counters and active alerts."""
        with self._lock:
            return {
                "event_counters": dict(self._counters),
                "alert_count": len(self._alerts),
                "alerts": [
                    {
                        "alert_type": a.alert_type,
                        "severity": a.severity,
                        "actor_id": a.actor_id,
                        "count": a.count,
                        "message": a.message,
                        "timestamp": a.timestamp,
                    }
                    for a in self._alerts[-20:]
                ],
            }


OptionalAlertList = List[SecurityAlert]
