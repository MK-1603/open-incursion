"""Secure Credential Manager for OpenClone AI providers."""
from __future__ import annotations

import os
from typing import Dict, Optional, Tuple


PROVIDER_ENV_VARS: Dict[str, Tuple[str, ...]] = {
    "openai": ("OPENAI_API_KEY",),
    "claude": ("ANTHROPIC_API_KEY",),
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "kimi": ("KIMI_API_KEY",),
    "qwen": ("DASHSCOPE_API_KEY",),
}

SERVICE_NAME = "openclone-ai"


def mask_secret(secret: Optional[str]) -> str:
    if not secret:
        return "[NOT_SET]"
    s = secret.strip()
    if len(s) <= 8:
        return "****"
    return f"{s[:4]}...{s[-4:]}"


class ProviderCredentialManager:
    """Resolves, validates, masks, and stores provider credentials via env vars or OS keyring."""

    def __init__(self, keyring_backend: Optional[object] = None) -> None:
        self._keyring = keyring_backend
        if self._keyring is None:
            try:
                import keyring  # type: ignore

                self._keyring = keyring
            except Exception:
                self._keyring = None
        self._session_store: Dict[str, str] = {}

    @staticmethod
    def normalize_provider(provider: str) -> str:
        p = provider.strip().lower()
        if p in ("anthropic", "claude"):
            return "claude"
        if p in ("google", "gemini"):
            return "gemini"
        if p in ("moonshot", "kimi"):
            return "kimi"
        if p in ("alibaba", "dashscope", "qwen"):
            return "qwen"
        return p

    def get_key(self, provider: str) -> Tuple[Optional[str], str]:
        p = self.normalize_provider(provider)
        if p in self._session_store and self._session_store[p].strip():
            return self._session_store[p].strip(), "session"
        for env_var in PROVIDER_ENV_VARS.get(p, ()):
            val = os.environ.get(env_var, "").strip()
            if val:
                return val, f"env:{env_var}"
        if self._keyring is not None:
            try:
                val = self._keyring.get_password(SERVICE_NAME, p)  # type: ignore[attr-defined]
                if val and val.strip():
                    return val.strip(), "keyring"
            except Exception:
                pass
        return None, "none"

    def set_key(self, provider: str, api_key: str) -> str:
        p = self.normalize_provider(provider)
        clean = api_key.strip()
        if not clean or len(clean) < 6:
            raise ValueError("API key appears empty or too short.")
        if self._keyring is not None:
            try:
                self._keyring.set_password(SERVICE_NAME, p, clean)  # type: ignore[attr-defined]
                self._session_store[p] = clean
                return "keyring"
            except Exception:
                pass
        # Session-only memory store (never writes plaintext secrets to ordinary config files)
        self._session_store[p] = clean
        return "session"

    def remove_key(self, provider: str) -> bool:
        p = self.normalize_provider(provider)
        removed = False
        if p in self._session_store:
            del self._session_store[p]
            removed = True
        if self._keyring is not None:
            try:
                self._keyring.delete_password(SERVICE_NAME, p)  # type: ignore[attr-defined]
                removed = True
            except Exception:
                pass
        return removed

    def describe(self, provider: str) -> Dict[str, str]:
        p = self.normalize_provider(provider)
        key, source = self.get_key(p)
        return {
            "provider": p,
            "configured": "true" if key else "false",
            "source": source,
            "masked": mask_secret(key),
            "env_vars": ", ".join(PROVIDER_ENV_VARS.get(p, ())),
        }
