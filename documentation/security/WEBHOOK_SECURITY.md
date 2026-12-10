# Webhook Security

## Overview

Inbound webhook verification is implemented in `src/security/webhook_security.py` (`WebhookSecurityVerifier`).

## Controls

1. **HMAC-SHA256 Signature Verification:** Computes `hmac.new(secret, signed_payload, hashlib.sha256)` and compares signatures using `hmac.compare_digest` to prevent timing attacks.
2. **Timestamp Skew Window:** Rejects webhook payloads whose timestamp falls outside the configured tolerance window (e.g., 300 seconds) to mitigate stale replay attempts.
3. **Replay / Nonce Protection:** Tracks seen delivery/nonce IDs within the active window and rejects duplicate deliveries.
4. **Secret Rotation:** Supports verifying against current and previous signing secrets during rotation windows without downtime.
