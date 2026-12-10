"""Independent OpenAI API Provider (Responses API, Streaming, Model Discovery & Usage)."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from src.openclone.accounts.registry import (
    ProviderAuthState,
    UnifiedProviderRegistry,
    VerificationMilestones,
)
from src.openclone.accounts.security import CredentialSecurityManager, redact_secrets
from src.openclone.ai.adapters import HttpTransport, OpenAIAdapter
from src.openclone.ai.credentials import mask_secret
from src.openclone.ai.models import ProviderResponse


class OpenAIAuthentication:
    """Manages OpenAI API keys independently from ChatGPT account OAuth."""

    NAMESPACE = "openai-api"
    KEY_NAME = "api_key"
    ENV_VARS = ("OPENAI_API_KEY",)

    def __init__(self, security: Optional[CredentialSecurityManager] = None) -> None:
        self.security = security or CredentialSecurityManager()

    def get_key(self) -> Tuple[Optional[str], str]:
        return self.security.get_secret(self.NAMESPACE, self.KEY_NAME, env_vars=self.ENV_VARS)

    def set_key(self, api_key: str) -> Dict[str, str]:
        clean = (api_key or "").strip()
        if len(clean) < 10:
            raise ValueError("OpenAI API key appears invalid or too short.")
        return self.security.set_secret(self.NAMESPACE, self.KEY_NAME, clean)

    def clear_key(self) -> bool:
        return self.security.delete_secret(self.NAMESPACE, self.KEY_NAME)

    def describe(self) -> Dict[str, Any]:
        key, source = self.get_key()
        return {
            "configured": bool(key),
            "source": source,
            "masked": mask_secret(key),
        }


class OpenAIModelRegistry:
    """Tracks default and API-discovered OpenAI models."""

    DEFAULT_MODEL = "gpt-4.1-mini"

    def __init__(self) -> None:
        self.selected_model: str = self.DEFAULT_MODEL
        self.discovered_models: List[str] = []

    def update_discovered(self, models: List[str]) -> None:
        self.discovered_models = list(models)


class OpenAIConnectionValidator:
    """Validates OpenAI API key authenticity against `/v1/models`."""

    def __init__(self, adapter: OpenAIAdapter) -> None:
        self.adapter = adapter

    def validate(self, api_key: Optional[str]) -> Dict[str, Any]:
        if not api_key:
            return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "error": "OPENAI_API_KEY is not configured."}
        res = self.adapter.test_connection(api_key, timeout=10.0)
        code = int(res.get("status_code", 0))
        if 200 <= code < 300:
            return {"ok": True, "state": ProviderAuthState.CONNECTED.value, "status_code": code}
        if code in (401, 403):
            return {
                "ok": False,
                "state": ProviderAuthState.NOT_AUTHORIZED.value,
                "status_code": code,
                "error": redact_secrets(str(res.get("error") or "Invalid OpenAI API key."), (api_key,)),
            }
        if code == 429:
            return {
                "ok": False,
                "state": ProviderAuthState.CONNECTED.value,
                "rate_limited": True,
                "status_code": 429,
                "error": "OpenAI API rate limit reached (HTTP 429).",
            }
        return {
            "ok": False,
            "state": ProviderAuthState.FAILED.value,
            "status_code": code,
            "error": redact_secrets(str(res.get("error") or "Network or server error."), (api_key,)),
        }


class OpenAIUsageMonitor:
    """Tracks OpenAI API request counts, token consumption, and rate-limit events."""

    def __init__(self) -> None:
        self.requests: int = 0
        self.failures: int = 0
        self.rate_limits: int = 0
        self.input_tokens: int = 0
        self.output_tokens: int = 0
        self.total_tokens: int = 0
        self.last_error: str = ""

    def record(self, resp: ProviderResponse) -> None:
        self.requests += 1
        if not resp.ok:
            self.failures += 1
            self.last_error = resp.error
            if resp.status == "RATE_LIMITED":
                self.rate_limits += 1
        self.input_tokens += resp.input_tokens
        self.output_tokens += resp.output_tokens
        self.total_tokens += resp.total_tokens

    def summary(self) -> Dict[str, Any]:
        return {
            "requests": self.requests,
            "failures": self.failures,
            "rate_limits": self.rate_limits,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "last_error": self.last_error,
        }


class OpenAIRequestManager:
    """Executes Responses API requests (non-streaming and SSE streaming) with timeouts & retries."""

    def __init__(
        self,
        adapter: OpenAIAdapter,
        usage: OpenAIUsageMonitor,
        stream_transport: Optional[Callable[[str, Dict[str, str], Dict[str, Any], float], Iterator[str]]] = None,
    ) -> None:
        self.adapter = adapter
        self.usage = usage
        self._stream_transport = stream_transport or self._default_stream_transport

    @staticmethod
    def _default_stream_transport(
        url: str,
        headers: Dict[str, str],
        body: Dict[str, Any],
        timeout: float,
    ) -> Iterator[str]:
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", **headers},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw_line in resp:
                yield raw_line.decode("utf-8", errors="replace").rstrip("\r\n")

    def respond(
        self,
        api_key: str,
        prompt: str,
        *,
        model: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 1,
    ) -> ProviderResponse:
        res = self.adapter.generate(api_key, prompt, model=model, timeout=timeout, max_retries=max_retries)
        res.error = redact_secrets(res.error, (api_key,))
        self.usage.record(res)
        return res

    def stream_respond(
        self,
        api_key: str,
        prompt: str,
        *,
        model: Optional[str] = None,
        timeout: float = 30.0,
    ) -> Iterator[str]:
        mdl = model or self.adapter.default_model
        lines = self._stream_transport(
            f"{self.adapter.base_url}/responses",
            {"Authorization": f"Bearer {api_key}"},
            {"model": mdl, "input": prompt, "stream": True},
            timeout,
        )
        for line in lines:
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                evt = json.loads(payload)
                if evt.get("type") == "response.output_text.delta" and evt.get("delta"):
                    yield str(evt["delta"])
            except Exception:
                continue


class OpenAIProvider:
    """High-level OpenAI API provider facade for `openai connect/status/models/test/disconnect`."""

    def __init__(
        self,
        *,
        security: Optional[CredentialSecurityManager] = None,
        registry: Optional[UnifiedProviderRegistry] = None,
        transport: Optional[HttpTransport] = None,
    ) -> None:
        self.auth = OpenAIAuthentication(security=security)
        self.registry = registry or UnifiedProviderRegistry()
        self.adapter = OpenAIAdapter(transport=transport)
        self.models = OpenAIModelRegistry()
        self.validator = OpenAIConnectionValidator(self.adapter)
        self.usage = OpenAIUsageMonitor()
        self.requests = OpenAIRequestManager(self.adapter, self.usage)

    def connect(self, api_key: Optional[str] = None) -> Dict[str, Any]:
        if api_key:
            store_info = self.auth.set_key(api_key)
        else:
            existing, src = self.auth.get_key()
            if not existing:
                self.registry.update("openai", state=ProviderAuthState.NOT_CONFIGURED, last_error="No API key supplied.")
                return {
                    "ok": False,
                    "state": ProviderAuthState.NOT_CONFIGURED.value,
                    "error": "Provide an OpenAI API key or set OPENAI_API_KEY.",
                }
            store_info = {"backend": src, "warning": ""}

        key, _ = self.auth.get_key()
        val = self.validator.validate(key)
        st = ProviderAuthState(val["state"])
        self.registry.update(
            "openai",
            state=st,
            account_label=mask_secret(key),
            scopes=["api.responses", "api.models"] if val.get("ok") else [],
            milestones=VerificationMilestones(
                browser_opened=False,
                account_authenticated=bool(val.get("ok")),
                permissions_granted=bool(val.get("ok")),
                provider_connected=bool(val.get("ok")),
                model_inference_verified=False,
            ),
            last_error=str(val.get("error", "")),
        )
        return {
            "ok": bool(val.get("ok")),
            "state": st.value,
            "storage_backend": store_info["backend"],
            "storage_warning": store_info["warning"],
            "error": val.get("error", ""),
        }

    def status(self) -> Dict[str, Any]:
        desc = self.auth.describe()
        if not desc["configured"]:
            self.registry.update("openai", state=ProviderAuthState.NOT_CONFIGURED)
            return {
                "provider": "openai",
                "state": ProviderAuthState.NOT_CONFIGURED.value,
                **desc,
            }
        key, _ = self.auth.get_key()
        val = self.validator.validate(key)
        st = ProviderAuthState(val["state"])
        self.registry.update("openai", state=st, account_label=desc["masked"], last_error=str(val.get("error", "")))
        return {
            "provider": "openai",
            "state": st.value,
            **desc,
            "error": val.get("error", ""),
        }

    def list_models(self) -> Dict[str, Any]:
        key, _ = self.auth.get_key()
        if not key:
            return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "models": [], "error": "OPENAI_API_KEY not configured."}
        models = self.adapter.list_models(key)
        if not models:
            val = self.validator.validate(key)
            return {"ok": False, "state": val["state"], "models": [], "error": val.get("error", "Unable to list models.")}
        self.models.update_discovered(models)
        return {"ok": True, "state": ProviderAuthState.CONNECTED.value, "models": models}

    def test(self, prompt: str = "Reply with OK.", model: Optional[str] = None) -> Dict[str, Any]:
        key, _ = self.auth.get_key()
        if not key:
            return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "error": "OPENAI_API_KEY not configured."}
        resp = self.requests.respond(key, prompt, model=model)
        if resp.ok:
            self.registry.update(
                "openai",
                state=ProviderAuthState.CONNECTED,
                milestones=VerificationMilestones(
                    browser_opened=False,
                    account_authenticated=True,
                    permissions_granted=True,
                    provider_connected=True,
                    model_inference_verified=True,
                ),
                last_error="",
            )
            return {"ok": True, "state": ProviderAuthState.CONNECTED.value, "model": resp.model, "text": resp.text}
        return {"ok": False, "state": resp.status, "error": resp.error}

    def disconnect(self) -> Dict[str, Any]:
        self.auth.clear_key()
        rec = self.registry.disconnect("openai")
        return {"ok": True, "state": rec.state.value}
