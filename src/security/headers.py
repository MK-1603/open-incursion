"""HTTP Security Headers Policy (C17).

Provides hardened default response headers (CSP, HSTS, X-Frame-Options,
X-Content-Type-Options, Referrer-Policy, Permissions-Policy).
"""
from __future__ import annotations

from typing import Dict


def build_security_headers(*, allow_inline_script: bool = False) -> Dict[str, str]:
    """Return a hardened set of HTTP security response headers."""
    script_src = "'self' 'unsafe-inline'" if allow_inline_script else "'self'"
    return {
        "Content-Security-Policy": (
            f"default-src 'self'; script-src {script_src}; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'self'"
        ),
        "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
        "Cache-Control": "no-store",
    }
