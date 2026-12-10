"""Configurable Real-Time Technology Discovery & Source Adapters (Phase 6)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import json
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional


@dataclass
class RawDiscovery:
    name: str
    category: str  # ai_models, ai_tools, developer_ecosystem, agent_ecosystem, ui_ux, security
    source_url: str
    source_title: str
    source_type: str  # official_api, github_release, rss_feed, advisory, local_probe, community
    version: str
    release_date: Optional[str]
    summary: str
    verified_signature: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SourceHealth:
    adapter_name: str
    url: str
    available: bool
    last_checked_at: str
    latency_ms: float
    error: Optional[str] = None


class SourceAdapter:
    """Base class for configurable discovery source adapters with retry, cache & timeout."""

    def __init__(
        self,
        name: str,
        url: str,
        category: str,
        timeout_seconds: float = 5.0,
        max_retries: int = 2,
        cache_ttl_seconds: float = 300.0,
    ):
        self.name = name
        self.url = url
        self.category = category
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: Optional[List[RawDiscovery]] = None
        self._cache_at: float = 0.0
        self.last_health: Optional[SourceHealth] = None

    def fetch(self) -> List[RawDiscovery]:
        now = time.monotonic()
        if self._cache is not None and (now - self._cache_at) < self.cache_ttl_seconds:
            return list(self._cache)

        last_err: Optional[str] = None
        t0 = time.perf_counter()
        for attempt in range(self.max_retries + 1):
            try:
                items = self._fetch_once()
                latency = round((time.perf_counter() - t0) * 1000.0, 2)
                self.last_health = SourceHealth(
                    adapter_name=self.name,
                    url=self.url,
                    available=True,
                    last_checked_at=datetime.now(timezone.utc).isoformat(),
                    latency_ms=latency,
                )
                self._cache = items
                self._cache_at = time.monotonic()
                return list(items)
            except Exception as exc:
                last_err = str(exc)
                if attempt < self.max_retries:
                    time.sleep(0.05 * (attempt + 1))

        latency = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_health = SourceHealth(
            adapter_name=self.name,
            url=self.url,
            available=False,
            last_checked_at=datetime.now(timezone.utc).isoformat(),
            latency_ms=latency,
            error=last_err,
        )
        raise RuntimeError(f"Source '{self.name}' unavailable: {last_err}")

    def _fetch_once(self) -> List[RawDiscovery]:
        raise NotImplementedError


class HttpJsonReleaseAdapter(SourceAdapter):
    """Queries official JSON/GitHub release endpoints without assuming reachability."""

    def __init__(
        self,
        name: str,
        url: str,
        category: str,
        source_type: str = "github_release",
        parser: Optional[Callable[[Any], List[RawDiscovery]]] = None,
        timeout_seconds: float = 5.0,
        max_retries: int = 1,
    ):
        super().__init__(
            name=name,
            url=url,
            category=category,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
        )
        self.source_type = source_type
        self._parser = parser

    def _fetch_once(self) -> List[RawDiscovery]:
        req = urllib.request.Request(
            self.url,
            headers={"User-Agent": "OpenClone-Evolution-Engine/2.0", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
        if self._parser:
            return self._parser(data)
        if isinstance(data, dict) and "tag_name" in data:
            return [
                RawDiscovery(
                    name=data.get("name") or self.name,
                    category=self.category,
                    source_url=data.get("html_url") or self.url,
                    source_title=f"{self.name} {data.get('tag_name', '')}".strip(),
                    source_type=self.source_type,
                    version=str(data.get("tag_name", "unknown")),
                    release_date=data.get("published_at"),
                    summary=str(data.get("body", ""))[:400],
                    verified_signature=True,
                )
            ]
        return []


class CallableSourceAdapter(SourceAdapter):
    """Configurable adapter backed by a Python callable (for local/custom/test sources)."""

    def __init__(
        self,
        name: str,
        url: str,
        category: str,
        fn: Callable[[], List[RawDiscovery]],
        max_retries: int = 2,
    ):
        super().__init__(name=name, url=url, category=category, max_retries=max_retries)
        self._fn = fn

    def _fetch_once(self) -> List[RawDiscovery]:
        return self._fn()


def build_default_adapters() -> List[SourceAdapter]:
    """Configure official release/advisory channels (gracefully handled when offline)."""
    return [
        HttpJsonReleaseAdapter(
            name="mcp-specification-releases",
            url="https://api.github.com/repos/modelcontextprotocol/specification/releases/latest",
            category="agent_ecosystem",
            source_type="github_release",
            timeout_seconds=2.5,
            max_retries=0,
        ),
        HttpJsonReleaseAdapter(
            name="a2a-protocol-releases",
            url="https://api.github.com/repos/google/A2A/releases/latest",
            category="agent_ecosystem",
            source_type="github_release",
            timeout_seconds=2.5,
            max_retries=0,
        ),
        HttpJsonReleaseAdapter(
            name="python-security-advisories",
            url="https://api.github.com/repos/pypa/advisory-database/releases/latest",
            category="security",
            source_type="advisory",
            timeout_seconds=2.5,
            max_retries=0,
        ),
    ]
