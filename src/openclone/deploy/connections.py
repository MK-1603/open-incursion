"""Centralized Account Connection Manager for GitHub, Vercel, and Render."""
from __future__ import annotations

import os
import shutil
import subprocess
from typing import Any, Dict, List, Optional, Tuple

from src.openclone.ai.credentials import mask_secret


PROVIDER_ENV_MAP: Dict[str, Tuple[str, ...]] = {
    "github": ("GITHUB_TOKEN", "GH_TOKEN"),
    "vercel": ("VERCEL_TOKEN",),
    "render": ("RENDER_API_KEY",),
}

CLI_BIN_MAP: Dict[str, str] = {
    "github": "gh",
    "vercel": "vercel",
    "render": "render",
}


class ConnectionManager:
    """Manages independent, non-shared connections to GitHub, Vercel, and Render."""

    SUPPORTED = ("github", "vercel", "render")

    def __init__(self) -> None:
        self._session_tokens: Dict[str, str] = {}

    @staticmethod
    def _normalize(provider: str) -> str:
        p = provider.strip().lower()
        if p not in PROVIDER_ENV_MAP:
            raise ValueError(f"Unsupported provider '{provider}'. Supported: {', '.join(PROVIDER_ENV_MAP)}")
        return p

    def get_token(self, provider: str) -> Tuple[Optional[str], str]:
        p = self._normalize(provider)
        if p in self._session_tokens and self._session_tokens[p]:
            return self._session_tokens[p], "session"
        for env_var in PROVIDER_ENV_MAP[p]:
            val = os.environ.get(env_var, "").strip()
            if val:
                return val, f"env:{env_var}"
        return None, "none"

    def connect(self, provider: str, token: Optional[str] = None) -> Dict[str, Any]:
        p = self._normalize(provider)
        if token and token.strip():
            self._session_tokens[p] = token.strip()
            return {"provider": p, "connected": True, "source": "session", "masked": mask_secret(token)}
        cli = CLI_BIN_MAP[p]
        if shutil.which(cli):
            return {
                "provider": p,
                "connected": False,
                "cli_available": True,
                "next_step": f"Run `{cli} auth login` (or `{cli} login`) in your terminal, or set {PROVIDER_ENV_MAP[p][0]}.",
            }
        return {
            "provider": p,
            "connected": False,
            "cli_available": False,
            "next_step": f"Set {PROVIDER_ENV_MAP[p][0]} environment variable.",
        }

    def disconnect(self, provider: str) -> Dict[str, Any]:
        p = self._normalize(provider)
        removed = p in self._session_tokens
        self._session_tokens.pop(p, None)
        return {"provider": p, "disconnected_session": removed}

    def inspect(self, provider: str) -> Dict[str, Any]:
        p = self._normalize(provider)
        tok, source = self.get_token(p)
        cli = CLI_BIN_MAP[p]
        cli_path = shutil.which(cli)
        cli_authed = False
        cli_detail = "CLI not installed"
        if cli_path and p == "github":
            proc = subprocess.run([cli_path, "auth", "status"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=5)
            cli_authed = proc.returncode == 0
            cli_detail = (proc.stdout or proc.stderr).strip().splitlines()[0] if (proc.stdout or proc.stderr) else ""
        elif cli_path:
            cli_detail = f"CLI present at {cli_path}"

        status = "CONFIGURED" if (tok or cli_authed) else "NOT_CONFIGURED"
        return {
            "provider": p,
            "status": status,
            "token_source": source,
            "masked_token": mask_secret(tok),
            "cli_available": bool(cli_path),
            "cli_authenticated": cli_authed,
            "detail": cli_detail,
        }

    def list_connections(self) -> List[Dict[str, Any]]:
        return [self.inspect(p) for p in self.SUPPORTED]
