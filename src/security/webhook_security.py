"""Webhook Security: HMAC-SHA256 Signatures & Replay Protection (C12).

Verifies webhook signatures in constant time, enforces a timestamp tolerance
window, and rejects replayed delivery IDs / nonces.
"""
from __future__ import annotations

import hashlib
import hmac
import threading
import time
from typing import Dict, Optional


class WebhookSecurityError(PermissionError):
    """Raised when webhook signature, timestamp, or replay check fails."""


class WebhookSecurityVerifier:
    """Verifies signed webhooks with timestamp window and replay cache."""

    def __init__(self, secret: str, tolerance_seconds: int = 300):
        if not secret:
            raise ValueError("Webhook signing secret must be non-empty.")
        self._secret = secret.encode("utf-8")
        self.tolerance_seconds = max(30, int(tolerance_seconds))
        self._seen_deliveries: Dict[str, int] = {}
        self._lock = threading.Lock()

    def sign(self, payload: bytes, timestamp: int) -> str:
        """Compute `sha256=<hex>` HMAC signature over `timestamp.payload`."""
        signed_payload = f"{int(timestamp)}.".encode("utf-8") + payload
        digest = hmac.new(self._secret, signed_payload, hashlib.sha256).hexdigest()
        return f"sha256={digest}"

    def verify(
        self,
        payload: bytes,
        signature_header: str,
        timestamp: int,
        delivery_id: str,
        *,
        now: Optional[int] = None,
    ) -> bool:
        """Verify HMAC signature, timestamp freshness, and non-replay of delivery_id."""
        if not signature_header or not signature_header.startswith("sha256="):
            raise WebhookSecurityError("Missing or malformed webhook signature header.")
        if not delivery_id:
            raise WebhookSecurityError("Missing webhook delivery_id for replay protection.")

        current_ts = int(time.time()) if now is None else int(now)
        if abs(current_ts - int(timestamp)) > self.tolerance_seconds:
            raise WebhookSecurityError("Webhook timestamp outside allowed tolerance window.")

        expected = self.sign(payload, timestamp)
        if not hmac.compare_digest(expected, signature_header.strip()):
            raise WebhookSecurityError("Webhook HMAC signature mismatch.")

        with self._lock:
            cutoff = current_ts - self.tolerance_seconds
            expired = [k for k, ts in self._seen_deliveries.items() if ts < cutoff]
            for k in expired:
                del self._seen_deliveries[k]
            if delivery_id in self._seen_deliveries:
                raise WebhookSecurityError(f"Replay detected for webhook delivery_id {delivery_id!r}.")
            self._seen_deliveries[delivery_id] = int(timestamp)

        return True
