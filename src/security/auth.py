"""Authentication, Password Hashing, MFA/TOTP, and Signed Token Management (C01).

Python 3.10+ stdlib only. Uses PBKDF2-HMAC-SHA256 for password hashing,
HMAC-SHA256 for stateless signed bearer tokens, and RFC 6238 TOTP for MFA.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import struct
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Set


class AuthenticationError(PermissionError):
    """Raised when authentication or token verification fails."""


@dataclass(frozen=True)
class TokenPayload:
    """Verified bearer token claims."""

    subject: str
    tenant_id: str
    role: str
    issued_at: int
    expires_at: int
    jti: str
    mfa_verified: bool = False


class AuthManager:
    """Stdlib-only authentication manager with PBKDF2, HMAC tokens, and TOTP."""

    PBKDF2_ITERATIONS = 310_000

    def __init__(self, signing_secret: Optional[str] = None, token_ttl_seconds: int = 3600):
        self._secret = (signing_secret or secrets.token_hex(32)).encode("utf-8")
        self.token_ttl_seconds = max(60, int(token_ttl_seconds))
        self._revoked_jtis: Set[str] = set()

    @classmethod
    def hash_password(cls, password: str, salt: Optional[bytes] = None) -> str:
        """Hash a password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
        if not password or len(password) < 8:
            raise ValueError("Password must be at least 8 characters.")
        actual_salt = salt if salt is not None else secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            actual_salt,
            cls.PBKDF2_ITERATIONS,
        )
        return f"pbkdf2_sha256${cls.PBKDF2_ITERATIONS}${base64.urlsafe_b64encode(actual_salt).decode()}${base64.urlsafe_b64encode(digest).decode()}"

    @staticmethod
    def verify_password(password: str, stored_hash: str) -> bool:
        """Verify a password against a stored PBKDF2-HMAC-SHA256 hash in constant time."""
        try:
            scheme, iter_s, salt_b64, digest_b64 = stored_hash.split("$", 3)
            if scheme != "pbkdf2_sha256":
                return False
            iterations = int(iter_s)
            salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
            expected = base64.urlsafe_b64decode(digest_b64.encode("ascii"))
        except Exception:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual, expected)

    def issue_token(
        self,
        subject: str,
        tenant_id: str,
        role: str,
        mfa_verified: bool = False,
        ttl_seconds: Optional[int] = None,
    ) -> str:
        """Issue an HMAC-SHA256 signed bearer token."""
        if not subject or not tenant_id or not role:
            raise ValueError("subject, tenant_id, and role are required.")
        now = int(time.time())
        ttl = self.token_ttl_seconds if ttl_seconds is None else max(1, int(ttl_seconds))
        payload: Dict[str, Any] = {
            "sub": subject,
            "tid": tenant_id,
            "role": role,
            "iat": now,
            "exp": now + ttl,
            "jti": secrets.token_hex(12),
            "mfa": bool(mfa_verified),
        }
        payload_b64 = base64.urlsafe_b64encode(
            json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        ).decode("ascii").rstrip("=")
        sig = hmac.new(self._secret, payload_b64.encode("ascii"), hashlib.sha256).digest()
        sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
        return f"{payload_b64}.{sig_b64}"

    def revoke_token(self, jti: str) -> None:
        """Revoke a token by its JTI."""
        if jti:
            self._revoked_jtis.add(jti)

    def verify_token(self, token: str, now: Optional[int] = None) -> TokenPayload:
        """Verify signature, expiration, and revocation status of a bearer token."""
        if not token or "." not in token:
            raise AuthenticationError("Malformed authentication token.")
        parts = token.split(".")
        if len(parts) != 2:
            raise AuthenticationError("Malformed authentication token.")
        payload_b64, sig_b64 = parts
        expected_sig = hmac.new(self._secret, payload_b64.encode("ascii"), hashlib.sha256).digest()
        expected_sig_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
        if not hmac.compare_digest(sig_b64, expected_sig_b64):
            raise AuthenticationError("Invalid token signature.")
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        try:
            data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        except Exception as exc:
            raise AuthenticationError("Corrupt token payload.") from exc
        current_ts = int(time.time()) if now is None else int(now)
        if int(data.get("exp", 0)) <= current_ts:
            raise AuthenticationError("Authentication token expired.")
        jti = str(data.get("jti", ""))
        if not jti or jti in self._revoked_jtis:
            raise AuthenticationError("Authentication token has been revoked.")
        return TokenPayload(
            subject=str(data["sub"]),
            tenant_id=str(data["tid"]),
            role=str(data["role"]),
            issued_at=int(data["iat"]),
            expires_at=int(data["exp"]),
            jti=jti,
            mfa_verified=bool(data.get("mfa", False)),
        )

    @staticmethod
    def generate_totp(secret_b32: str, timestamp: Optional[int] = None, step: int = 30, digits: int = 6) -> str:
        """Generate an RFC 6238 TOTP code using HMAC-SHA1."""
        padded = secret_b32.strip().upper()
        padded += "=" * (-len(padded) % 8)
        key = base64.b32decode(padded)
        counter = (int(time.time()) if timestamp is None else int(timestamp)) // step
        msg = struct.pack(">Q", counter)
        digest = hmac.new(key, msg, hashlib.sha1).digest()
        offset = digest[-1] & 0x0F
        code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
        return str(code_int % (10 ** digits)).zfill(digits)

    @classmethod
    def verify_totp(cls, secret_b32: str, code: str, timestamp: Optional[int] = None, window: int = 1) -> bool:
        """Verify a TOTP code within +/- `window` 30-second steps."""
        if not code or not code.isdigit():
            return False
        ts = int(time.time()) if timestamp is None else int(timestamp)
        for delta in range(-window, window + 1):
            candidate = cls.generate_totp(secret_b32, timestamp=ts + delta * 30)
            if hmac.compare_digest(candidate, code.strip()):
                return True
        return False
