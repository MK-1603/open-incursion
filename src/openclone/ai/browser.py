"""Safe Browser Launcher for AI web applications (backed by Chrome BrowserManager)."""
from __future__ import annotations

import webbrowser
from typing import Callable, Dict, Optional

from src.openclone.accounts.browser import (
    ALLOWED_BROWSER_TARGETS,
    BrowserLauncher as ChromeFirstLauncher,
    BrowserManager,
    ChromeDetector,
)


ALLOWED_AI_DESTINATIONS: Dict[str, str] = dict(ALLOWED_BROWSER_TARGETS)


class BrowserLauncher:
    """Opens allowlisted web interfaces in Google Chrome (or system fallback)."""

    def __init__(self, opener: Optional[Callable[[str], bool]] = None) -> None:
        if opener is not None:
            launcher = ChromeFirstLauncher(
                detector=ChromeDetector(which_fn=lambda _: None, path_exists=lambda _: False, registry_lookup=lambda: None),
                system_opener=opener,
                allow_system_fallback=True,
            )
            self._manager = BrowserManager(launcher=launcher)
        else:
            self._manager = BrowserManager()

    @staticmethod
    def list_targets() -> Dict[str, str]:
        return dict(ALLOWED_AI_DESTINATIONS)

    def open_target(self, target: str) -> Dict[str, object]:
        res = self._manager.open_target(target)
        if res.get("ok") and "note" not in res:
            res["note"] = "Browser apps are separate from API providers and no prompt was sent."
        return res
