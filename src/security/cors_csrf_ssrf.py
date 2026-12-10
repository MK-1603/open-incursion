"""CORS, CSRF, and SSRF Protections (C08, C09, C10).

Python 3.10+ stdlib only using urllib.parse, ipaddress, socket, hmac, and secrets.
"""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import secrets
import socket
from typing import Dict, Iterable, Optional, Set
from urllib.parse import urlparse


class CorsError(PermissionError):
    """Raised when a cross-origin request violates CORS policy."""


class CsrfError(PermissionError):
    """Raised when CSRF validation fails."""


class SsrfError(PermissionError):
    """Raised when an outbound URL targets a forbidden or internal address."""


class CorsPolicy:
    """Strict CORS policy disallowing wildcard '*' with credentials."""

    def __init__(self, allowed_origins: Iterable[str], allow_credentials: bool = True):
        self.allowed_origins: Set[str] = {o.rstrip("/") for o in allowed_origins if o}
        self.allow_credentials = bool(allow_credentials)
        if self.allow_credentials and "*" in self.allowed_origins:
            raise ValueError("Wildcard origin '*' cannot be combined with allow_credentials=True.")

    def evaluate(self, origin: Optional[str]) -> Dict[str, str]:
        """Return CORS headers for an allowed origin, or raise CorsError."""
        if not origin:
            return {}
        normalized = origin.rstrip("/")
        if normalized not in self.allowed_origins:
            raise CorsError(f"Origin {origin!r} is not in the CORS allowlist.")
        headers = {
            "Access-Control-Allow-Origin": normalized,
            "Vary": "Origin",
        }
        if self.allow_credentials:
            headers["Access-Control-Allow-Credentials"] = "true"
        return headers


class CsrfProtector:
    """HMAC-bound CSRF token generator and validator."""

    def __init__(self, secret: Optional[str] = None):
        self._secret = (secret or secrets.token_hex(32)).encode("utf-8")

    def generate_token(self, session_id: str) -> str:
        """Bind a random nonce to a session_id via HMAC-SHA256."""
        if not session_id:
            raise CsrfError("Session ID required for CSRF token generation.")
        nonce = secrets.token_hex(16)
        mac = hmac.new(self._secret, f"{session_id}:{nonce}".encode("utf-8"), hashlib.sha256).hexdigest()
        return f"{nonce}.{mac}"

    def validate_token(self, session_id: str, token: Optional[str]) -> bool:
        """Validate CSRF token against session_id in constant time."""
        if not session_id or not token or "." not in token:
            raise CsrfError("Missing or malformed CSRF token.")
        nonce, provided_mac = token.split(".", 1)
        expected_mac = hmac.new(self._secret, f"{session_id}:{nonce}".encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(provided_mac, expected_mac):
            raise CsrfError("Invalid CSRF token.")
        return True


class SsrfGuard:
    """Blocks private, loopback, link-local, metadata, and non-HTTP(S) URLs."""

    BLOCKED_HOSTNAMES: Set[str] = {
        "localhost",
        "localhost.localdomain",
        "metadata.google.internal",
        "169.254.169.254",
    }

    @classmethod
    def _is_forbidden_ip(cls, ip_str: str) -> bool:
        ip = ipaddress.ip_address(ip_str)
        return (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        )

    @classmethod
    def validate_url(cls, url: str, *, resolve_dns: bool = False) -> str:
        """Validate that an outbound URL is HTTP(S) and not targeting internal/metadata networks."""
        if not url:
            raise SsrfError("Empty URL rejected.")
        parsed = urlparse(url)
        if parsed.scheme.lower() not in {"http", "https"}:
            raise SsrfError(f"Disallowed URL scheme {parsed.scheme!r} for outbound request.")
        host = (parsed.hostname or "").strip().lower()
        if not host or host in cls.BLOCKED_HOSTNAMES:
            raise SsrfError(f"Blocked SSRF target hostname: {host!r}")
        try:
            if cls._is_forbidden_ip(host):
                raise SsrfError(f"Blocked SSRF target IP address: {host}")
        except ValueError:
            # Hostname is a domain name, not an IP literal
            pass

        if resolve_dns:
            try:
                infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
                for info in infos:
                    addr = info[4][0]
                    if cls._is_forbidden_ip(addr):
                        raise SsrfError(f"DNS resolved {host!r} to forbidden IP {addr}")
            except socket.gaierror as exc:
                raise SsrfError(f"Unable to resolve host {host!r}") from exc

        return url
