"""Centralized Application Registry and Truthful Application Status Engine."""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse


class ApplicationState(str, Enum):
    REGISTERED = "REGISTERED"
    LAUNCHABLE = "LAUNCHABLE"
    LAUNCHED = "LAUNCHED"
    ACCESSIBLE = "ACCESSIBLE"
    AUTHENTICATED = "AUTHENTICATED"
    CONNECTED = "CONNECTED"
    OPERATIONAL = "OPERATIONAL"
    ERROR = "ERROR"
    UNKNOWN = "UNKNOWN"


_SAFE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")


def validate_app_url(url: str) -> Tuple[bool, str]:
    """Validate that an application URL uses HTTPS with a valid hostname and no unsafe characters."""
    raw = (url or "").strip()
    if not raw:
        return False, "URL cannot be empty."
    if any(ch.isspace() or ord(ch) < 32 for ch in raw):
        return False, "URL contains invalid whitespace or control characters."
    parsed = urlparse(raw)
    if parsed.scheme.lower() != "https":
        return False, f"Unsupported URL scheme '{parsed.scheme or 'none'}'; only HTTPS is permitted."
    host = (parsed.hostname or "").strip().lower()
    if not host or "." not in host:
        return False, f"Invalid URL host '{host}'."
    return True, ""


@dataclass
class ApplicationSpec:
    app_id: str
    display_name: str
    url: str
    category: str = "general"
    default_browser: str = "chrome"
    custom_browser: Optional[str] = None
    browser_profile: Optional[str] = None
    launch_args: List[str] = field(default_factory=list)
    enabled: bool = True
    auth_verification: str = "none"  # none | github | chatgpt | openai
    documentation: str = ""
    description: str = ""
    builtin: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


BUILTIN_APPLICATIONS: Tuple[ApplicationSpec, ...] = (
    ApplicationSpec("chatgpt", "ChatGPT", "https://chatgpt.com", category="ai-assistant", auth_verification="chatgpt", documentation="docs/integrations/CHATGPT_BROWSER_INTEGRATION.md"),
    ApplicationSpec("claude", "Claude", "https://claude.ai", category="ai-assistant"),
    ApplicationSpec("gemini", "Gemini", "https://gemini.google.com", category="ai-assistant"),
    ApplicationSpec("github", "GitHub", "https://github.com", category="vcs", auth_verification="github", documentation="docs/integrations/GITHUB_AUTHENTICATION.md"),
    ApplicationSpec("google-ai-studio", "Google AI Studio", "https://aistudio.google.com", category="ai-platform"),
    ApplicationSpec("huggingface", "Hugging Face", "https://huggingface.co", category="ml-platform"),
    ApplicationSpec("vercel", "Vercel", "https://vercel.com", category="deployment"),
    ApplicationSpec("render", "Render", "https://render.com", category="deployment"),
    ApplicationSpec("neon", "Neon", "https://neon.tech", category="database"),
    ApplicationSpec("cloudflare", "Cloudflare", "https://dash.cloudflare.com", category="infrastructure"),
    ApplicationSpec("openai", "OpenAI Platform", "https://platform.openai.com", category="ai-platform", auth_verification="openai", documentation="docs/integrations/OPENAI_API_INTEGRATION.md"),
    ApplicationSpec("kimi", "Kimi", "https://www.kimi.com", category="ai-assistant"),
    ApplicationSpec("qwen", "Qwen", "https://chat.qwen.ai", category="ai-assistant"),
)

APP_ALIASES: Dict[str, str] = {
    "ai": "chatgpt",
    "aistudio": "google-ai-studio",
    "google_ai_studio": "google-ai-studio",
    "hf": "huggingface",
}


class ApplicationRegistry:
    """Single source of truth for built-in and user-registered web applications."""

    def __init__(self, config_path: Optional[Path] = None) -> None:
        from src.openclone.accounts.security import _default_state_dir
        self._config_path = config_path or (_default_state_dir() / "apps.json")
        self._builtins: Dict[str, ApplicationSpec] = {
            app.app_id: ApplicationSpec(**app.to_dict()) for app in BUILTIN_APPLICATIONS
        }
        self._custom: Dict[str, ApplicationSpec] = {}
        self._overrides: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self._config_path.exists():
            return
        try:
            data = json.loads(self._config_path.read_text(encoding="utf-8"))
            for aid, item in (data.get("custom") or {}).items():
                if not isinstance(item, dict):
                    continue
                ok, _ = validate_app_url(str(item.get("url", "")))
                if not ok:
                    continue
                self._custom[aid] = ApplicationSpec(
                    app_id=aid,
                    display_name=str(item.get("display_name", aid)),
                    url=str(item["url"]),
                    category=str(item.get("category", "custom")),
                    default_browser=str(item.get("default_browser", "chrome")),
                    custom_browser=item.get("custom_browser"),
                    browser_profile=item.get("browser_profile"),
                    launch_args=list(item.get("launch_args") or []),
                    enabled=bool(item.get("enabled", True)),
                    auth_verification="none",
                    documentation=str(item.get("documentation", "")),
                    description=str(item.get("description", "")),
                    builtin=False,
                )
            for aid, ov in (data.get("overrides") or {}).items():
                if isinstance(ov, dict) and aid in self._builtins:
                    self._overrides[aid] = ov
        except Exception:
            pass

    def _save(self) -> None:
        try:
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "version": 1,
                "custom": {k: v.to_dict() for k, v in self._custom.items()},
                "overrides": self._overrides,
            }
            self._config_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except OSError:
            pass

    @staticmethod
    def normalize_id(app_id: str) -> str:
        key = (app_id or "").strip().lower().replace(" ", "-")
        return APP_ALIASES.get(key, key)

    def get(self, app_id: str) -> Optional[ApplicationSpec]:
        aid = self.normalize_id(app_id)
        if aid in self._builtins:
            base = ApplicationSpec(**self._builtins[aid].to_dict())
            ov = self._overrides.get(aid) or {}
            if "custom_browser" in ov:
                base.custom_browser = ov["custom_browser"]
            if "browser_profile" in ov:
                base.browser_profile = ov["browser_profile"]
            if "enabled" in ov:
                base.enabled = bool(ov["enabled"])
            return base
        return self._custom.get(aid)

    def list_apps(self, category: Optional[str] = None) -> List[ApplicationSpec]:
        items: List[ApplicationSpec] = []
        for aid in self._builtins:
            spec = self.get(aid)
            if spec is not None:
                items.append(spec)
        for aid in sorted(self._custom):
            items.append(self._custom[aid])
        if category:
            c = category.strip().lower()
            items = [i for i in items if i.category.lower() == c]
        return items

    def allowed_hosts(self) -> Tuple[str, ...]:
        hosts = {"auth.openai.com", "openai.com"}
        for spec in self.list_apps():
            h = (urlparse(spec.url).hostname or "").lower()
            if h:
                hosts.add(h)
        return tuple(sorted(hosts))

    def register_custom(
        self,
        *,
        app_id: str,
        display_name: str,
        url: str,
        category: str = "custom",
        preferred_browser: str = "chrome",
        description: str = "",
        browser_profile: Optional[str] = None,
    ) -> Dict[str, Any]:
        aid = self.normalize_id(app_id)
        if not _SAFE_ID_RE.match(aid):
            return {"ok": False, "error_code": "INVALID_APPLICATION_ID", "error": f"Invalid application ID '{app_id}'."}
        if aid in self._builtins:
            return {"ok": False, "error_code": "UNSUPPORTED_OPERATION", "error": f"Cannot overwrite built-in application '{aid}'."}
        ok_url, url_err = validate_app_url(url)
        if not ok_url:
            return {"ok": False, "error_code": "INVALID_URL", "error": url_err}
        spec = ApplicationSpec(
            app_id=aid,
            display_name=(display_name or aid).strip(),
            url=url.strip(),
            category=(category or "custom").strip().lower(),
            default_browser=(preferred_browser or "chrome").strip().lower(),
            browser_profile=browser_profile,
            description=(description or "").strip(),
            builtin=False,
        )
        self._custom[aid] = spec
        self._save()
        return {"ok": True, "application": spec.to_dict()}

    def configure(
        self,
        app_id: str,
        *,
        custom_browser: Optional[str] = None,
        browser_profile: Optional[str] = None,
        enabled: Optional[bool] = None,
    ) -> Dict[str, Any]:
        aid = self.normalize_id(app_id)
        spec = self.get(aid)
        if spec is None:
            return {"ok": False, "error_code": "UNKNOWN_APPLICATION", "error": f"Unknown application '{app_id}'."}
        if aid in self._builtins:
            ov = self._overrides.setdefault(aid, {})
            if custom_browser is not None:
                ov["custom_browser"] = custom_browser.strip().lower() or None
            if browser_profile is not None:
                ov["browser_profile"] = browser_profile.strip() or None
            if enabled is not None:
                ov["enabled"] = bool(enabled)
        else:
            c = self._custom[aid]
            if custom_browser is not None:
                c.custom_browser = custom_browser.strip().lower() or None
            if browser_profile is not None:
                c.browser_profile = browser_profile.strip() or None
            if enabled is not None:
                c.enabled = bool(enabled)
        self._save()
        updated = self.get(aid)
        return {"ok": True, "application": updated.to_dict() if updated else {}}

    def remove_custom(self, app_id: str) -> Dict[str, Any]:
        aid = self.normalize_id(app_id)
        if aid in self._builtins:
            return {"ok": False, "error_code": "UNSUPPORTED_OPERATION", "error": f"Cannot remove built-in application '{aid}'."}
        if aid not in self._custom:
            return {"ok": False, "error_code": "UNKNOWN_APPLICATION", "error": f"Custom application '{app_id}' not found."}
        del self._custom[aid]
        self._save()
        return {"ok": True, "removed": aid}
