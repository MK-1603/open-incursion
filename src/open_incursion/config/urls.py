"""URL configuration, named UI routing, and redirect/query security validation."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from typing import Any, Mapping
from urllib.parse import urlencode, urljoin, urlparse

NAMED_UI_ROUTES: dict[str, str] = {
    "dashboard": "/",
    "agents": "/agents",
    "skills": "/skills",
    "workflows": "/workflows",
    "integrations": "/integrations",
    "mcp": "/mcp",
    "projects": "/projects",
    "repositories": "/repositories",
    "memory": "/memory",
    "automation": "/automation",
    "monitoring": "/monitoring",
    "configuration": "/configuration",
    "security": "/security",
    "execution_history": "/execution-history",
}

SENSITIVE_QUERY_KEYS: frozenset[str] = frozenset(
    {
        "token",
        "access_token",
        "refresh_token",
        "id_token",
        "api_key",
        "apikey",
        "secret",
        "client_secret",
        "password",
        "passwd",
        "pwd",
        "auth",
        "authorization",
        "bearer",
        "credential",
        "credentials",
        "private_key",
        "session_key",
    }
)

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")


def _normalize_base_url(url: str) -> str:
    cleaned = url.strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Invalid base URL: {url!r}")
    if parsed.username or parsed.password:
        raise ValueError("Base URL must not contain embedded credentials")
    return cleaned


@dataclass(frozen=True)
class UrlConfig:
    """Centralized URL configuration and security validation for Open Incursion."""

    environment: str = "dev"
    dev_base_url: str = "http://127.0.0.1:8787"
    prod_base_url: str = "https://platform.open-incursion.local"
    allowed_redirect_hosts: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        env = self.environment.lower().strip()
        if env not in {"dev", "prod"}:
            raise ValueError(f"environment must be 'dev' or 'prod', got {self.environment!r}")
        object.__setattr__(self, "environment", env)
        object.__setattr__(self, "dev_base_url", _normalize_base_url(self.dev_base_url))
        object.__setattr__(self, "prod_base_url", _normalize_base_url(self.prod_base_url))

    @property
    def base_url(self) -> str:
        """Return the active base URL for the configured environment."""
        return self.prod_base_url if self.environment == "prod" else self.dev_base_url

    def list_routes(self) -> dict[str, str]:
        """Return a copy of all 14 named UI routes."""
        return dict(NAMED_UI_ROUTES)

    def route_path(self, route_name: str) -> str:
        """Return the relative path for a named UI route."""
        if route_name not in NAMED_UI_ROUTES:
            raise KeyError(f"Unknown UI route: {route_name!r}")
        return NAMED_UI_ROUTES[route_name]

    def route_url(self, route_name: str, query: Mapping[str, Any] | None = None) -> str:
        """Build a full URL for one of the 14 named UI routes."""
        path = self.route_path(route_name)
        return self.build_url(path, query=query)

    def api_url(self, path: str, query: Mapping[str, Any] | None = None) -> str:
        """Build a full API URL under the active base URL."""
        normalized = "/" + path.lstrip("/")
        return self.build_url(normalized, query=query)

    def build_url(self, path: str, query: Mapping[str, Any] | None = None) -> str:
        """Build a full URL while rejecting credentials in query parameters."""
        if not path.startswith("/"):
            raise ValueError(f"Path must start with '/': {path!r}")
        self.reject_credentials_in_query(path)
        full = urljoin(self.base_url + "/", path.lstrip("/"))
        if query:
            self.reject_credentials_in_query(query)
            encoded = urlencode([(str(k), str(v)) for k, v in query.items()])
            separator = "&" if "?" in full else "?"
            full = f"{full}{separator}{encoded}"
        return full

    @staticmethod
    def reject_credentials_in_query(url_or_query: str | Mapping[str, Any]) -> None:
        """Reject URLs or query mappings that contain credential-like parameters or userinfo."""
        if isinstance(url_or_query, Mapping):
            for key in url_or_query:
                if str(key).strip().lower() in SENSITIVE_QUERY_KEYS:
                    raise ValueError(f"Credential-like query parameter is forbidden: {key!r}")
            return

        parsed = urlparse(url_or_query)
        if parsed.username or parsed.password:
            raise ValueError("Embedded credentials in URL userinfo are forbidden")
        if parsed.query:
            for pair in parsed.query.split("&"):
                if not pair:
                    continue
                key = pair.split("=", 1)[0].strip().lower()
                if key in SENSITIVE_QUERY_KEYS:
                    raise ValueError(f"Credential-like query parameter is forbidden: {key!r}")

    def validate_redirect(self, target: str) -> str:
        """Validate a redirect target against open-redirect and credential-leakage attacks."""
        if not target or not isinstance(target, str):
            raise ValueError("Redirect target must be a non-empty string")
        if _CONTROL_CHAR_RE.search(target) or "\\" in target:
            raise ValueError("Redirect target contains illegal control characters or backslashes")

        self.reject_credentials_in_query(target)
        parsed = urlparse(target)

        # Allow strictly relative paths like "/mcp" or "/projects?id=1", never "//evil.com".
        if not parsed.scheme and not parsed.netloc:
            if not target.startswith("/") or target.startswith("//"):
                raise ValueError(f"Unsafe relative redirect target: {target!r}")
            return target

        if parsed.scheme not in {"http", "https"}:
            raise ValueError(f"Disallowed redirect scheme: {parsed.scheme!r}")

        active = urlparse(self.base_url)
        allowed_hosts = {active.netloc.lower(), *(h.lower() for h in self.allowed_redirect_hosts)}
        if parsed.netloc.lower() not in allowed_hosts:
            raise ValueError(f"Open redirect blocked to untrusted host: {parsed.netloc!r}")

        if self.environment == "prod" and parsed.scheme != "https":
            raise ValueError("Production redirects must use HTTPS")

        return target

    def validate_endpoint(self, url: str, *, allow_local: bool = True) -> str:
        """Validate an external MCP or service endpoint against SSRF and unsafe schemes."""
        if not url or not isinstance(url, str):
            raise ValueError("Endpoint URL must be a non-empty string")
        if _CONTROL_CHAR_RE.search(url):
            raise ValueError("Endpoint URL contains illegal control characters")

        self.reject_credentials_in_query(url)
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError(f"Invalid endpoint URL: {url!r}")

        if self.environment == "prod" and parsed.scheme != "https" and not allow_local:
            raise ValueError("Production remote endpoints must use HTTPS")

        hostname = parsed.hostname.lower()
        if not allow_local:
            if hostname in {"localhost", "127.0.0.1", "::1"}:
                raise ValueError(f"Localhost endpoint blocked when allow_local=False: {url!r}")
            try:
                ip = ipaddress.ip_address(hostname)
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                    raise ValueError(f"Private or loopback IP endpoint blocked: {url!r}")
            except ValueError as exc:
                if "blocked" in str(exc):
                    raise
                # Non-IP DNS hostname is acceptable here.

        return url
