"""Universal Multi-Browser Detection, Profile Validation, URL Allowlist, and Safe Launching."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from src.openclone.accounts.apps import ApplicationRegistry, ApplicationState, validate_app_url
from src.openclone.accounts.registry import ProviderAuthState, UnifiedProviderRegistry


SUPPORTED_BROWSERS: Tuple[str, ...] = ("chrome", "edge", "firefox", "brave")

_SAFE_PROFILE_RE = re.compile(r"^[A-Za-z0-9 ._-]{1,64}$")

ALLOWED_BROWSER_TARGETS: Dict[str, str] = {
    app.app_id: app.url for app in ApplicationRegistry().list_apps()
}
ALLOWED_BROWSER_TARGETS["ai"] = "https://chatgpt.com"

ALLOWED_BROWSER_HOSTS: Tuple[str, ...] = ApplicationRegistry().allowed_hosts()

_BROWSER_META: Dict[str, Dict[str, Any]] = {
    "chrome": {
        "display_name": "Google Chrome",
        "win_exe": "chrome.exe",
        "win_paths": [
            ("PROGRAMFILES", ("Google", "Chrome", "Application", "chrome.exe")),
            ("PROGRAMFILES(X86)", ("Google", "Chrome", "Application", "chrome.exe")),
            ("LOCALAPPDATA", ("Google", "Chrome", "Application", "chrome.exe")),
        ],
        "mac_app": "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "bins": ("chrome", "google-chrome", "google-chrome-stable", "chromium"),
        "new_tab_flag": "--new-tab",
        "profile_flag": "--profile-directory",
    },
    "edge": {
        "display_name": "Microsoft Edge",
        "win_exe": "msedge.exe",
        "win_paths": [
            ("PROGRAMFILES(X86)", ("Microsoft", "Edge", "Application", "msedge.exe")),
            ("PROGRAMFILES", ("Microsoft", "Edge", "Application", "msedge.exe")),
            ("LOCALAPPDATA", ("Microsoft", "Edge", "Application", "msedge.exe")),
        ],
        "mac_app": "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "bins": ("msedge", "microsoft-edge", "microsoft-edge-stable"),
        "new_tab_flag": "--new-tab",
        "profile_flag": "--profile-directory",
    },
    "firefox": {
        "display_name": "Mozilla Firefox",
        "win_exe": "firefox.exe",
        "win_paths": [
            ("PROGRAMFILES", ("Mozilla Firefox", "firefox.exe")),
            ("PROGRAMFILES(X86)", ("Mozilla Firefox", "firefox.exe")),
        ],
        "mac_app": "/Applications/Firefox.app/Contents/MacOS/firefox",
        "bins": ("firefox",),
        "new_tab_flag": "-new-tab",
        "profile_flag": "-P",
    },
    "brave": {
        "display_name": "Brave",
        "win_exe": "brave.exe",
        "win_paths": [
            ("PROGRAMFILES", ("BraveSoftware", "Brave-Browser", "Application", "brave.exe")),
            ("PROGRAMFILES(X86)", ("BraveSoftware", "Brave-Browser", "Application", "brave.exe")),
            ("LOCALAPPDATA", ("BraveSoftware", "Brave-Browser", "Application", "brave.exe")),
        ],
        "mac_app": "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "bins": ("brave", "brave-browser"),
        "new_tab_flag": "--new-tab",
        "profile_flag": "--profile-directory",
    },
}


class BrowserURLValidator:
    """Validates destination URLs against strict HTTPS + dynamic/allowlisted hosts."""

    def __init__(self, allowed_hosts: Optional[Tuple[str, ...]] = None) -> None:
        self._allowed_hosts = tuple(h.lower() for h in (allowed_hosts or ALLOWED_BROWSER_HOSTS))

    def validate(self, url: str, extra_hosts: Tuple[str, ...] = ()) -> Tuple[bool, str]:
        ok_basic, err = validate_app_url(url)
        if not ok_basic:
            return False, err
        host = (urlparse(url).hostname or "").lower()
        allowed = self._allowed_hosts + tuple(h.lower() for h in extra_hosts)
        if host in allowed or any(host.endswith(f".{h}") for h in allowed):
            return True, ""
        return False, f"Host '{host}' is not in the OpenClone browser allowlist."


class MultiBrowserDetector:
    """Detects Chrome, Edge, Firefox, and Brave via Windows Registry, standard paths, macOS apps, and PATH."""

    def __init__(
        self,
        platform_name: Optional[str] = None,
        registry_lookup: Optional[Callable[[str], Optional[str]]] = None,
        path_exists: Optional[Callable[[str], bool]] = None,
        which_fn: Optional[Callable[[str], Optional[str]]] = None,
    ) -> None:
        self._platform = platform_name or sys.platform
        self._registry_lookup = registry_lookup or self._default_registry_lookup
        self._path_exists = path_exists or (lambda p: Path(p).is_file())
        self._which = which_fn or shutil.which

    def _default_registry_lookup(self, exe_name: str) -> Optional[str]:
        if self._platform != "win32":
            return None
        try:
            import winreg  # type: ignore

            subkey = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}"
            hives = [
                (winreg.HKEY_CURRENT_USER, subkey),
                (winreg.HKEY_LOCAL_MACHINE, subkey),
                (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}"),
            ]
            for hive, key_path in hives:
                try:
                    with winreg.OpenKey(hive, key_path) as k:
                        val, _ = winreg.QueryValueEx(k, "")
                        if isinstance(val, str) and val.strip():
                            return val.strip().strip('"')
                except OSError:
                    continue
        except Exception:
            return None
        return None

    def detect_browser(self, browser_id: str) -> Dict[str, Any]:
        bid = (browser_id or "").strip().lower()
        if bid not in _BROWSER_META:
            return {"browser": bid, "available": False, "path": None, "source": "unsupported"}
        meta = _BROWSER_META[bid]

        if self._platform == "win32":
            reg_path = self._registry_lookup(meta["win_exe"])
            if reg_path and self._path_exists(reg_path):
                return {"browser": bid, "display_name": meta["display_name"], "available": True, "path": reg_path, "source": "windows-registry"}
            for env_key, parts in meta["win_paths"]:
                base = os.environ.get(env_key, "").strip()
                if base:
                    cand = str(Path(base).joinpath(*parts))
                    if self._path_exists(cand):
                        return {"browser": bid, "display_name": meta["display_name"], "available": True, "path": cand, "source": "standard-path"}

        if self._platform == "darwin":
            mac_app = meta["mac_app"]
            if self._path_exists(mac_app):
                return {"browser": bid, "display_name": meta["display_name"], "available": True, "path": mac_app, "source": "macos-application"}

        for bin_name in meta["bins"]:
            found = self._which(bin_name)
            if found and self._path_exists(found):
                return {"browser": bid, "display_name": meta["display_name"], "available": True, "path": found, "source": f"path:{bin_name}"}

        return {"browser": bid, "display_name": meta["display_name"], "available": False, "path": None, "source": "not-found"}

    def detect_all(self) -> Dict[str, Dict[str, Any]]:
        return {bid: self.detect_browser(bid) for bid in SUPPORTED_BROWSERS}


class ChromeDetector(MultiBrowserDetector):
    """Backward-compatible Google Chrome detector."""

    def __init__(
        self,
        platform_name: Optional[str] = None,
        registry_lookup: Optional[Callable[[], Optional[str]]] = None,
        path_exists: Optional[Callable[[str], bool]] = None,
        which_fn: Optional[Callable[[str], Optional[str]]] = None,
    ) -> None:
        wrapped_reg = (lambda _exe: registry_lookup()) if registry_lookup is not None else None
        super().__init__(
            platform_name=platform_name,
            registry_lookup=wrapped_reg,
            path_exists=path_exists,
            which_fn=which_fn,
        )

    def detect(self) -> Dict[str, Any]:
        return self.detect_browser("chrome")


class BrowserLauncher:
    """Launches validated URLs using argument arrays in the selected browser or system fallback."""

    def __init__(
        self,
        detector: Optional[MultiBrowserDetector] = None,
        validator: Optional[BrowserURLValidator] = None,
        chrome_runner: Optional[Callable[..., bool]] = None,
        system_opener: Optional[Callable[[str], bool]] = None,
        allow_system_fallback: bool = True,
    ) -> None:
        self.detector = detector or MultiBrowserDetector()
        self.validator = validator or BrowserURLValidator()
        self._process_runner = chrome_runner or self._default_process_runner
        self._system_opener = system_opener or webbrowser.open
        self.allow_system_fallback = allow_system_fallback

    @staticmethod
    def _default_process_runner(exe_path: str, url: str, args: Optional[List[str]] = None) -> bool:
        cmd = [exe_path, *(args or ["--new-tab"]), url]
        try:
            subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except Exception:
            return False

    def _invoke_runner(self, exe_path: str, url: str, args: List[str]) -> bool:
        try:
            return bool(self._process_runner(exe_path, url, args))  # type: ignore[call-arg]
        except TypeError:
            return bool(self._process_runner(exe_path, url))

    def open_url(
        self,
        url: str,
        *,
        browser: Optional[str] = "chrome",
        prefer_chrome: bool = True,
        profile: Optional[str] = None,
        extra_hosts: Tuple[str, ...] = (),
        strict_browser: bool = False,
    ) -> Dict[str, Any]:
        ok, err = self.validator.validate(url, extra_hosts=extra_hosts)
        if not ok:
            return {"ok": False, "url": url, "browser": "none", "error_code": "INVALID_URL", "error": err}

        if profile is not None and not _SAFE_PROFILE_RE.match(profile.strip()):
            return {
                "ok": False,
                "url": url,
                "browser": browser or "none",
                "error_code": "INVALID_BROWSER_PROFILE",
                "error": f"Invalid browser profile '{profile}'.",
            }

        target_browser = (browser or ("chrome" if prefer_chrome else "")).strip().lower()
        if target_browser and target_browser not in SUPPORTED_BROWSERS:
            return {
                "ok": False,
                "url": url,
                "browser": target_browser,
                "error_code": "UNSUPPORTED_OPERATION",
                "error": f"Unsupported browser '{target_browser}'. Supported: {', '.join(SUPPORTED_BROWSERS)}",
            }

        if target_browser:
            det = self.detector.detect_browser(target_browser)
            if det["available"] and det["path"]:
                meta = _BROWSER_META[target_browser]
                args: List[str] = [meta["new_tab_flag"]]
                if profile:
                    args.append(f"{meta['profile_flag']}={profile.strip()}" if target_browser != "firefox" else profile.strip())
                    if target_browser == "firefox":
                        args = ["-P", profile.strip(), meta["new_tab_flag"]]
                launched = self._invoke_runner(str(det["path"]), url, args)
                if launched:
                    return {
                        "ok": True,
                        "url": url,
                        "browser": target_browser,
                        "browser_path": det["path"],
                        "chrome_path": det["path"] if target_browser == "chrome" else None,
                        "source": det["source"],
                        "profile": profile,
                    }
                return {
                    "ok": False,
                    "url": url,
                    "browser": target_browser,
                    "error_code": "LAUNCH_FAILURE",
                    "error": f"Failed to launch {meta['display_name']}.",
                }
            if strict_browser:
                return {
                    "ok": False,
                    "url": url,
                    "browser": target_browser,
                    "error_code": "BROWSER_NOT_INSTALLED",
                    "error": f"{_BROWSER_META[target_browser]['display_name']} is not installed.",
                }

        if self.allow_system_fallback:
            opened = bool(self._system_opener(url))
            if opened:
                return {
                    "ok": True,
                    "url": url,
                    "browser": "system-default",
                    "warning": "Preferred browser not detected; used system default browser.",
                }
            return {
                "ok": False,
                "url": url,
                "browser": "none",
                "error_code": "LAUNCH_FAILURE",
                "error": "Failed to open system default browser.",
            }

        return {
            "ok": False,
            "url": url,
            "browser": "none",
            "error_code": "BROWSER_NOT_INSTALLED",
            "error": "Requested browser is not installed and system fallback is disabled.",
        }


class BrowserManager:
    """Centralized manager for browsers, profiles, and allowlisted application launches."""

    def __init__(
        self,
        launcher: Optional[BrowserLauncher] = None,
        app_registry: Optional[ApplicationRegistry] = None,
        provider_registry: Optional[UnifiedProviderRegistry] = None,
        config_path: Optional[Path] = None,
    ) -> None:
        self.launcher = launcher or BrowserLauncher()
        self.apps = app_registry or ApplicationRegistry()
        self.providers = provider_registry or UnifiedProviderRegistry()
        from src.openclone.accounts.security import _default_state_dir
        self._config_path = config_path or (_default_state_dir() / "browser_config.json")
        self._config: Dict[str, Any] = {"default_browser": "chrome", "profiles": {}}
        self._load_config()

    def _load_config(self) -> None:
        if not self._config_path.exists():
            return
        try:
            data = json.loads(self._config_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._config["default_browser"] = str(data.get("default_browser", "chrome")).lower()
                self._config["profiles"] = dict(data.get("profiles") or {})
        except Exception:
            pass

    def _save_config(self) -> None:
        try:
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            self._config_path.write_text(json.dumps(self._config, indent=2), encoding="utf-8")
        except OSError:
            pass

    def list_targets(self) -> Dict[str, str]:
        return {app.app_id: app.url for app in self.apps.list_apps()}

    def list_browsers(self) -> List[Dict[str, Any]]:
        det = self.launcher.detector.detect_all()
        return [det[b] for b in SUPPORTED_BROWSERS]

    def get_default(self) -> str:
        return str(self._config.get("default_browser", "chrome"))

    def set_default(self, browser: str) -> Dict[str, Any]:
        b = (browser or "").strip().lower()
        if b not in SUPPORTED_BROWSERS:
            return {
                "ok": False,
                "error_code": "UNSUPPORTED_OPERATION",
                "error": f"Unsupported browser '{browser}'. Supported: {', '.join(SUPPORTED_BROWSERS)}",
            }
        self._config["default_browser"] = b
        self._save_config()
        return {"ok": True, "default_browser": b}

    def configure(self, *, default_browser: Optional[str] = None, browser: Optional[str] = None, profile: Optional[str] = None) -> Dict[str, Any]:
        if default_browser is not None:
            res = self.set_default(default_browser)
            if not res.get("ok"):
                return res
        if profile is not None:
            if not _SAFE_PROFILE_RE.match(profile.strip()):
                return {"ok": False, "error_code": "INVALID_BROWSER_PROFILE", "error": f"Invalid browser profile '{profile}'."}
            target_b = (browser or self.get_default()).strip().lower()
            if target_b not in SUPPORTED_BROWSERS:
                return {"ok": False, "error_code": "UNSUPPORTED_OPERATION", "error": f"Unsupported browser '{target_b}'."}
            self._config.setdefault("profiles", {})[target_b] = profile.strip()
            self._save_config()
        return {"ok": True, "default_browser": self.get_default(), "profiles": dict(self._config.get("profiles") or {})}

    def list_profiles(self, browser: Optional[str] = None) -> Dict[str, Any]:
        b = (browser or self.get_default()).strip().lower()
        configured = (self._config.get("profiles") or {}).get(b)
        return {
            "browser": b,
            "configured_profile": configured,
            "note": "OpenClone never reads private browser profile cookies or credentials.",
        }

    def status(self) -> Dict[str, Any]:
        det = self.launcher.detector.detect_all()
        chrome = det["chrome"]
        return {
            "default_preference": self.get_default(),
            "chrome_available": bool(chrome["available"]),
            "chrome_path": chrome["path"],
            "detection_source": chrome["source"],
            "browsers": det,
            "system_fallback_enabled": self.launcher.allow_system_fallback,
            "allowed_targets": sorted(self.list_targets().keys()),
        }

    def _auth_and_integration_status(self, auth_verification: str) -> Tuple[str, str]:
        if auth_verification in ("github", "chatgpt", "openai"):
            rec = self.providers.get(auth_verification)
            if rec.state == ProviderAuthState.CONNECTED:
                return ApplicationState.AUTHENTICATED.value, "CONNECTED"
            return rec.state.value, "NOT_CONNECTED"
        return ApplicationState.UNKNOWN.value, "NOT_CONNECTED"

    def open_target(
        self,
        target: str,
        *,
        browser: Optional[str] = None,
        profile: Optional[str] = None,
    ) -> Dict[str, Any]:
        spec = self.apps.get(target)
        if spec is None:
            return {
                "ok": False,
                "target": target,
                "application": target,
                "launch_status": ApplicationState.ERROR.value,
                "error_code": "UNKNOWN_APPLICATION",
                "error": f"Unsupported browser target '{target}'. Allowed: {', '.join(sorted(self.list_targets().keys()))}",
            }
        if not spec.enabled:
            return {
                "ok": False,
                "application": spec.app_id,
                "error_code": "UNSUPPORTED_OPERATION",
                "error": f"Application '{spec.app_id}' is disabled.",
            }

        chosen_browser = (browser or spec.custom_browser or self.get_default() or spec.default_browser).strip().lower()
        chosen_profile = profile or spec.browser_profile or (self._config.get("profiles") or {}).get(chosen_browser)
        extra_hosts = self.apps.allowed_hosts()

        res = self.launcher.open_url(
            spec.url,
            browser=chosen_browser,
            profile=chosen_profile,
            extra_hosts=extra_hosts,
            strict_browser=bool(browser),
        )
        auth_st, integ_st = self._auth_and_integration_status(spec.auth_verification)
        res["target"] = spec.app_id
        res["application"] = spec.app_id
        res["launch_status"] = ApplicationState.LAUNCHED.value if res.get("ok") else ApplicationState.ERROR.value
        res["authentication_status"] = auth_st
        res["integration_status"] = integ_st
        if res.get("ok"):
            res["note"] = "Website opened successfully. No API request or account integration was performed."
        return res

    def open_auth_url(self, url: str) -> Dict[str, Any]:
        """Open a validated OAuth authorization URL in the default/Chrome browser."""
        return self.launcher.open_url(url, browser=self.get_default(), extra_hosts=self.apps.allowed_hosts())
