"""Unified Provider Registry with Independent Auth States & Verification Milestones."""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class ProviderAuthState(str, Enum):
    NOT_INSTALLED = "NOT_INSTALLED"
    NOT_CONFIGURED = "NOT_CONFIGURED"
    AUTHENTICATING = "AUTHENTICATING"
    CONNECTED = "CONNECTED"
    NOT_AUTHORIZED = "NOT_AUTHORIZED"
    EXPIRED = "EXPIRED"
    FAILED = "FAILED"
    DISCONNECTED = "DISCONNECTED"


@dataclass
class VerificationMilestones:
    """Tracks distinct verification stages so identity != permission != inference."""

    browser_opened: bool = False
    account_authenticated: bool = False
    permissions_granted: bool = False
    provider_connected: bool = False
    model_inference_verified: bool = False


@dataclass
class ProviderRecord:
    provider_id: str
    display_name: str
    auth_mode: str
    state: ProviderAuthState = ProviderAuthState.NOT_CONFIGURED
    account_label: str = ""
    scopes: List[str] = field(default_factory=list)
    milestones: VerificationMilestones = field(default_factory=VerificationMilestones)
    last_error: str = ""
    updated_at: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "display_name": self.display_name,
            "auth_mode": self.auth_mode,
            "state": self.state.value,
            "account_label": self.account_label,
            "scopes": list(self.scopes),
            "milestones": asdict(self.milestones),
            "last_error": self.last_error,
            "updated_at": self.updated_at,
        }


class UnifiedProviderRegistry:
    """Maintains independent authentication states for GitHub, ChatGPT, and OpenAI API."""

    CANONICAL_PROVIDERS: Dict[str, Dict[str, str]] = {
        "github": {"display_name": "GitHub", "auth_mode": "gh-cli-oauth"},
        "chatgpt": {"display_name": "ChatGPT", "auth_mode": "sign-in-with-chatgpt-oauth"},
        "claude": {"display_name": "Claude", "auth_mode": "claude-cli-or-anthropic-api"},
        "openai": {"display_name": "OpenAI API", "auth_mode": "api-key"},
        "vercel": {"display_name": "Vercel", "auth_mode": "vercel-cli-or-token"},
    }

    def __init__(self, state_file: Optional[Path] = None) -> None:
        from src.openclone.accounts.security import _default_state_dir
        self._state_file = state_file or (_default_state_dir() / "providers_state.json")
        self._records: Dict[str, ProviderRecord] = {
            pid: ProviderRecord(
                provider_id=pid,
                display_name=meta["display_name"],
                auth_mode=meta["auth_mode"],
            )
            for pid, meta in self.CANONICAL_PROVIDERS.items()
        }
        self._load()

    def _load(self) -> None:
        if not self._state_file.exists():
            return
        try:
            raw = json.loads(self._state_file.read_text(encoding="utf-8"))
            for pid, item in (raw.get("providers") or {}).items():
                if pid not in self._records or not isinstance(item, dict):
                    continue
                ms = item.get("milestones") or {}
                self._records[pid] = ProviderRecord(
                    provider_id=pid,
                    display_name=self._records[pid].display_name,
                    auth_mode=self._records[pid].auth_mode,
                    state=ProviderAuthState(item.get("state", ProviderAuthState.NOT_CONFIGURED.value)),
                    account_label=str(item.get("account_label", "")),
                    scopes=list(item.get("scopes") or []),
                    milestones=VerificationMilestones(
                        browser_opened=bool(ms.get("browser_opened", False)),
                        account_authenticated=bool(ms.get("account_authenticated", False)),
                        permissions_granted=bool(ms.get("permissions_granted", False)),
                        provider_connected=bool(ms.get("provider_connected", False)),
                        model_inference_verified=bool(ms.get("model_inference_verified", False)),
                    ),
                    last_error=str(item.get("last_error", "")),
                    updated_at=str(item.get("updated_at", "")),
                )
        except Exception:
            pass

    def _save(self) -> None:
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "providers": {pid: rec.to_dict() for pid, rec in self._records.items()},
        }
        self._state_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def get(self, provider_id: str) -> ProviderRecord:
        pid = provider_id.strip().lower()
        if pid not in self._records:
            raise ValueError(f"Unknown provider '{provider_id}'. Expected one of: {', '.join(self._records)}")
        return self._records[pid]

    def update(
        self,
        provider_id: str,
        *,
        state: Optional[ProviderAuthState] = None,
        account_label: Optional[str] = None,
        scopes: Optional[List[str]] = None,
        milestones: Optional[VerificationMilestones] = None,
        last_error: Optional[str] = None,
    ) -> ProviderRecord:
        rec = self.get(provider_id)
        if state is not None:
            rec.state = state
        if account_label is not None:
            rec.account_label = account_label
        if scopes is not None:
            rec.scopes = list(scopes)
        if milestones is not None:
            rec.milestones = milestones
        if last_error is not None:
            rec.last_error = last_error
        rec.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self._save()
        return rec

    def disconnect(self, provider_id: str) -> ProviderRecord:
        return self.update(
            provider_id,
            state=ProviderAuthState.DISCONNECTED,
            account_label="",
            scopes=[],
            milestones=VerificationMilestones(),
            last_error="",
        )

    def list_all(self) -> List[Dict[str, Any]]:
        return [self._records[pid].to_dict() for pid in ("github", "chatgpt", "claude", "openai", "vercel")]
