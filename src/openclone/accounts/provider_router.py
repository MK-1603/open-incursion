"""Unified AI Provider Selection, Routing, and Config Persistence."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.accounts.chatgpt import ChatGPTAuthManager
from src.openclone.accounts.claude import ClaudeProvider
from src.openclone.accounts.openai_api import OpenAIProvider
from src.openclone.accounts.registry import ProviderAuthState
from src.openclone.accounts.security import _default_state_dir


SUPPORTED_AI_PROVIDERS = ("chatgpt", "claude", "openai")


class UnifiedProviderRouter:
    """Routes requests to ChatGPT, Claude, or OpenAI API without silent billing-risk fallbacks."""

    def __init__(self, state_dir: Optional[Path] = None) -> None:
        self._state_dir = state_dir or _default_state_dir()
        self._config_file = self._state_dir / "provider_router.json"
        self.default_provider = os.environ.get("OPENCLONE_DEFAULT_PROVIDER", "").strip().lower() or "chatgpt"
        self.default_model = os.environ.get("OPENCLONE_DEFAULT_MODEL", "").strip()
        self.allow_fallback = False
        self._load()

    def _load(self) -> None:
        if not self._config_file.exists():
            return
        try:
            data = json.loads(self._config_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                if data.get("default_provider"):
                    self.default_provider = str(data["default_provider"]).lower()
                if data.get("default_model") is not None:
                    self.default_model = str(data["default_model"])
                self.allow_fallback = bool(data.get("allow_fallback", False))
        except Exception:
            pass

    def _save(self) -> None:
        try:
            self._config_file.parent.mkdir(parents=True, exist_ok=True)
            self._config_file.write_text(
                json.dumps(
                    {
                        "default_provider": self.default_provider,
                        "default_model": self.default_model,
                        "allow_fallback": self.allow_fallback,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        except OSError:
            pass

    def use_provider(self, provider: str, *, model: Optional[str] = None) -> Dict[str, Any]:
        p = (provider or "").strip().lower()
        if p not in SUPPORTED_AI_PROVIDERS:
            return {
                "ok": False,
                "error": f"Unsupported provider '{provider}'. Supported: {', '.join(SUPPORTED_AI_PROVIDERS)}",
            }
        self.default_provider = p
        if model is not None:
            self.default_model = model.strip()
        self._save()
        return {"ok": True, "active_provider": self.default_provider, "default_model": self.default_model}

    def list_statuses(
        self,
        *,
        chatgpt: Optional[ChatGPTAuthManager] = None,
        claude: Optional[ClaudeProvider] = None,
        openai_prov: Optional[OpenAIProvider] = None,
    ) -> List[Dict[str, Any]]:
        cg = chatgpt or ChatGPTAuthManager(state_dir=self._state_dir)
        cl = claude or ClaudeProvider(state_dir=self._state_dir)
        oa = openai_prov or OpenAIProvider()

        cg_st = cg.status()
        cl_st = cl.status()
        oa_st = oa.status()

        return [
            {
                "provider": "chatgpt",
                "display_name": "ChatGPT",
                "state": cg_st["state"],
                "connected": cg_st["state"] == ProviderAuthState.CONNECTED.value,
                "active": self.default_provider == "chatgpt",
                "account": cg_st.get("account", ""),
                "plan_usage_granted": cg_st.get("plan_usage_granted", False),
            },
            {
                "provider": "claude",
                "display_name": "Claude",
                "state": cl_st["state"],
                "connected": cl_st["state"] == ProviderAuthState.CONNECTED.value,
                "active": self.default_provider == "claude",
                "account": cl_st.get("account", ""),
                "method": cl_st.get("method", "none"),
            },
            {
                "provider": "openai",
                "display_name": "OpenAI API",
                "state": oa_st["state"],
                "connected": oa_st["state"] == ProviderAuthState.CONNECTED.value,
                "active": self.default_provider == "openai",
                "account": oa_st.get("masked", ""),
            },
        ]
