"""Official-protocol Provider Adapters for OpenAI, Claude, Gemini, Kimi, and Alibaba Qwen."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional

from src.openclone.ai.models import AIProviderState, ProviderResponse


HttpTransport = Callable[[str, str, Dict[str, str], Optional[Dict[str, Any]], float], Dict[str, Any]]


def default_http_transport(
    method: str,
    url: str,
    headers: Dict[str, str],
    body: Optional[Dict[str, Any]],
    timeout: float,
) -> Dict[str, Any]:
    data_bytes = json.dumps(body).encode("utf-8") if body is not None else None
    req_headers = {"Content-Type": "application/json", **headers}
    req = urllib.request.Request(url, data=data_bytes, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return {"status_code": resp.status, "body": raw}
    except urllib.error.HTTPError as exc:
        err_body = ""
        try:
            err_body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        return {"status_code": exc.code, "body": err_body, "error": f"HTTP {exc.code}"}
    except TimeoutError as exc:
        return {"status_code": 0, "error": f"Request timed out: {exc}"}
    except Exception as exc:
        return {"status_code": 0, "error": str(exc)}


class ProviderAdapter(ABC):
    provider_id: str
    display_name: str
    default_model: str
    base_url: str

    def __init__(self, transport: Optional[HttpTransport] = None) -> None:
        self.transport = transport or default_http_transport

    @abstractmethod
    def test_connection(self, api_key: str, timeout: float = 10.0) -> Dict[str, Any]:
        """Verify live API authentication and connectivity."""

    @abstractmethod
    def list_models(self, api_key: str, timeout: float = 10.0) -> List[str]:
        """Discover available models from provider API."""

    @abstractmethod
    def generate(
        self,
        api_key: str,
        prompt: str,
        model: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 1,
    ) -> ProviderResponse:
        """Execute a real prompt request against the provider."""

    @staticmethod
    def _classify_http_status(code: int) -> str:
        if 200 <= code < 300:
            return AIProviderState.HEALTHY.value
        if code in (401, 403):
            return AIProviderState.AUTH_FAILED.value
        if code == 429:
            return AIProviderState.RATE_LIMITED.value
        if code >= 500:
            return AIProviderState.DEGRADED.value
        return AIProviderState.UNAVAILABLE.value

    def _run_with_retry(
        self,
        method: str,
        url: str,
        headers: Dict[str, str],
        body: Optional[Dict[str, Any]],
        timeout: float,
        max_retries: int,
    ) -> Dict[str, Any]:
        last: Dict[str, Any] = {"status_code": 0, "error": "No attempt made"}
        for attempt in range(max_retries + 1):
            last = self.transport(method, url, headers, body, timeout)
            code = int(last.get("status_code", 0))
            if 200 <= code < 300 or code in (400, 401, 403, 404):
                return last
            if attempt < max_retries:
                time.sleep(min(0.2 * (attempt + 1), 1.0))
        return last


class OpenAIAdapter(ProviderAdapter):
    """OpenAI adapter using Responses API (/v1/responses) and /v1/models."""

    provider_id = "openai"
    display_name = "OpenAI"
    default_model = "gpt-4.1-mini"
    base_url = "https://api.openai.com/v1"

    def test_connection(self, api_key: str, timeout: float = 10.0) -> Dict[str, Any]:
        resp = self.transport("GET", f"{self.base_url}/models", {"Authorization": f"Bearer {api_key}"}, None, timeout)
        code = int(resp.get("status_code", 0))
        return {"status": self._classify_http_status(code), "status_code": code, "error": resp.get("error", "")}

    def list_models(self, api_key: str, timeout: float = 10.0) -> List[str]:
        resp = self.transport("GET", f"{self.base_url}/models", {"Authorization": f"Bearer {api_key}"}, None, timeout)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return []
        try:
            data = json.loads(resp.get("body", "{}"))
            return [m["id"] for m in data.get("data", []) if isinstance(m, dict) and m.get("id")][:25]
        except Exception:
            return []

    def generate(self, api_key: str, prompt: str, model: Optional[str] = None, timeout: float = 30.0, max_retries: int = 1) -> ProviderResponse:
        mdl = model or self.default_model
        t0 = time.time()
        resp = self._run_with_retry(
            "POST",
            f"{self.base_url}/responses",
            {"Authorization": f"Bearer {api_key}"},
            {"model": mdl, "input": prompt},
            timeout,
            max_retries,
        )
        dur = round((time.time() - t0) * 1000, 2)
        code = int(resp.get("status_code", 0))
        if not (200 <= code < 300):
            return ProviderResponse(
                provider=self.provider_id,
                model=mdl,
                ok=False,
                error=resp.get("error") or resp.get("body", "Request failed"),
                status=self._classify_http_status(code),
                duration_ms=dur,
            )
        try:
            parsed = json.loads(resp.get("body", "{}"))
            text = parsed.get("output_text", "")
            if not text and isinstance(parsed.get("output"), list):
                parts = []
                for item in parsed["output"]:
                    for c in item.get("content", []):
                        if isinstance(c, dict) and c.get("text"):
                            parts.append(c["text"])
                text = "\n".join(parts)
            usage = parsed.get("usage") or {}
            in_tok = int(usage.get("input_tokens", 0))
            out_tok = int(usage.get("output_tokens", 0))
            return ProviderResponse(
                provider=self.provider_id,
                model=mdl,
                ok=True,
                text=text,
                status=AIProviderState.HEALTHY.value,
                duration_ms=dur,
                input_tokens=in_tok,
                output_tokens=out_tok,
                total_tokens=int(usage.get("total_tokens", in_tok + out_tok)),
            )
        except Exception as exc:
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=False, error=f"Malformed response: {exc}", status=AIProviderState.DEGRADED.value, duration_ms=dur)


class AnthropicAdapter(ProviderAdapter):
    """Anthropic Claude adapter using Messages API (/v1/messages)."""

    provider_id = "claude"
    display_name = "Anthropic Claude"
    default_model = "claude-3-5-sonnet-latest"
    base_url = "https://api.anthropic.com"

    def _headers(self, api_key: str) -> Dict[str, str]:
        return {"x-api-key": api_key, "anthropic-version": "2023-06-01"}

    def test_connection(self, api_key: str, timeout: float = 10.0) -> Dict[str, Any]:
        resp = self.transport("GET", f"{self.base_url}/v1/models", self._headers(api_key), None, timeout)
        code = int(resp.get("status_code", 0))
        return {"status": self._classify_http_status(code), "status_code": code, "error": resp.get("error", "")}

    def list_models(self, api_key: str, timeout: float = 10.0) -> List[str]:
        resp = self.transport("GET", f"{self.base_url}/v1/models", self._headers(api_key), None, timeout)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return []
        try:
            data = json.loads(resp.get("body", "{}"))
            return [m["id"] for m in data.get("data", []) if isinstance(m, dict) and m.get("id")][:25]
        except Exception:
            return []

    def generate(self, api_key: str, prompt: str, model: Optional[str] = None, timeout: float = 30.0, max_retries: int = 1) -> ProviderResponse:
        mdl = model or self.default_model
        t0 = time.time()
        resp = self._run_with_retry(
            "POST",
            f"{self.base_url}/v1/messages",
            self._headers(api_key),
            {"model": mdl, "max_tokens": 1024, "messages": [{"role": "user", "content": prompt}]},
            timeout,
            max_retries,
        )
        dur = round((time.time() - t0) * 1000, 2)
        code = int(resp.get("status_code", 0))
        if not (200 <= code < 300):
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=False, error=resp.get("error") or resp.get("body", "Request failed"), status=self._classify_http_status(code), duration_ms=dur)
        try:
            parsed = json.loads(resp.get("body", "{}"))
            text = "\n".join(c.get("text", "") for c in parsed.get("content", []) if isinstance(c, dict))
            usage = parsed.get("usage") or {}
            in_tok = int(usage.get("input_tokens", 0))
            out_tok = int(usage.get("output_tokens", 0))
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=True, text=text, status=AIProviderState.HEALTHY.value, duration_ms=dur, input_tokens=in_tok, output_tokens=out_tok, total_tokens=in_tok + out_tok)
        except Exception as exc:
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=False, error=f"Malformed response: {exc}", status=AIProviderState.DEGRADED.value, duration_ms=dur)


class GeminiAdapter(ProviderAdapter):
    """Google Gemini adapter using generativelanguage.googleapis.com v1beta."""

    provider_id = "gemini"
    display_name = "Google Gemini"
    default_model = "gemini-2.5-flash"
    base_url = "https://generativelanguage.googleapis.com/v1beta"

    def test_connection(self, api_key: str, timeout: float = 10.0) -> Dict[str, Any]:
        resp = self.transport("GET", f"{self.base_url}/models", {"x-goog-api-key": api_key}, None, timeout)
        code = int(resp.get("status_code", 0))
        return {"status": self._classify_http_status(code), "status_code": code, "error": resp.get("error", "")}

    def list_models(self, api_key: str, timeout: float = 10.0) -> List[str]:
        resp = self.transport("GET", f"{self.base_url}/models", {"x-goog-api-key": api_key}, None, timeout)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return []
        try:
            data = json.loads(resp.get("body", "{}"))
            return [m["name"].replace("models/", "") for m in data.get("models", []) if isinstance(m, dict) and m.get("name")][:25]
        except Exception:
            return []

    def generate(self, api_key: str, prompt: str, model: Optional[str] = None, timeout: float = 30.0, max_retries: int = 1) -> ProviderResponse:
        mdl = model or self.default_model
        t0 = time.time()
        resp = self._run_with_retry(
            "POST",
            f"{self.base_url}/models/{mdl}:generateContent",
            {"x-goog-api-key": api_key},
            {"contents": [{"parts": [{"text": prompt}]}]},
            timeout,
            max_retries,
        )
        dur = round((time.time() - t0) * 1000, 2)
        code = int(resp.get("status_code", 0))
        if not (200 <= code < 300):
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=False, error=resp.get("error") or resp.get("body", "Request failed"), status=self._classify_http_status(code), duration_ms=dur)
        try:
            parsed = json.loads(resp.get("body", "{}"))
            cands = parsed.get("candidates") or []
            parts = cands[0].get("content", {}).get("parts", []) if cands else []
            text = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict))
            usage = parsed.get("usageMetadata") or {}
            in_tok = int(usage.get("promptTokenCount", 0))
            out_tok = int(usage.get("candidatesTokenCount", 0))
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=True, text=text, status=AIProviderState.HEALTHY.value, duration_ms=dur, input_tokens=in_tok, output_tokens=out_tok, total_tokens=int(usage.get("totalTokenCount", in_tok + out_tok)))
        except Exception as exc:
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=False, error=f"Malformed response: {exc}", status=AIProviderState.DEGRADED.value, duration_ms=dur)


class _OpenAICompatibleAdapter(ProviderAdapter):
    """Shared OpenAI-compatible chat/completions & models adapter (used by Kimi and Qwen)."""

    def test_connection(self, api_key: str, timeout: float = 10.0) -> Dict[str, Any]:
        resp = self.transport("GET", f"{self.base_url}/models", {"Authorization": f"Bearer {api_key}"}, None, timeout)
        code = int(resp.get("status_code", 0))
        return {"status": self._classify_http_status(code), "status_code": code, "error": resp.get("error", "")}

    def list_models(self, api_key: str, timeout: float = 10.0) -> List[str]:
        resp = self.transport("GET", f"{self.base_url}/models", {"Authorization": f"Bearer {api_key}"}, None, timeout)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return []
        try:
            data = json.loads(resp.get("body", "{}"))
            return [m["id"] for m in data.get("data", []) if isinstance(m, dict) and m.get("id")][:25]
        except Exception:
            return []

    def generate(self, api_key: str, prompt: str, model: Optional[str] = None, timeout: float = 30.0, max_retries: int = 1) -> ProviderResponse:
        mdl = model or self.default_model
        t0 = time.time()
        resp = self._run_with_retry(
            "POST",
            f"{self.base_url}/chat/completions",
            {"Authorization": f"Bearer {api_key}"},
            {"model": mdl, "messages": [{"role": "user", "content": prompt}]},
            timeout,
            max_retries,
        )
        dur = round((time.time() - t0) * 1000, 2)
        code = int(resp.get("status_code", 0))
        if not (200 <= code < 300):
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=False, error=resp.get("error") or resp.get("body", "Request failed"), status=self._classify_http_status(code), duration_ms=dur)
        try:
            parsed = json.loads(resp.get("body", "{}"))
            choices = parsed.get("choices") or []
            text = choices[0].get("message", {}).get("content", "") if choices else ""
            usage = parsed.get("usage") or {}
            in_tok = int(usage.get("prompt_tokens", 0))
            out_tok = int(usage.get("completion_tokens", 0))
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=True, text=text, status=AIProviderState.HEALTHY.value, duration_ms=dur, input_tokens=in_tok, output_tokens=out_tok, total_tokens=int(usage.get("total_tokens", in_tok + out_tok)))
        except Exception as exc:
            return ProviderResponse(provider=self.provider_id, model=mdl, ok=False, error=f"Malformed response: {exc}", status=AIProviderState.DEGRADED.value, duration_ms=dur)


class KimiAdapter(_OpenAICompatibleAdapter):
    """Moonshot Kimi adapter (https://api.moonshot.ai/v1)."""

    provider_id = "kimi"
    display_name = "Moonshot Kimi"
    default_model = "moonshot-v1-8k"
    base_url = "https://api.moonshot.ai/v1"


class QwenAdapter(_OpenAICompatibleAdapter):
    """Alibaba Cloud Model Studio / DashScope Qwen adapter with region-configurable endpoint."""

    provider_id = "qwen"
    display_name = "Alibaba Qwen"
    default_model = "qwen-plus"
    REGION_ENDPOINTS = {
        "intl": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        "singapore": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        "cn": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "beijing": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "us": "https://dashscope-us.aliyuncs.com/compatible-mode/v1",
    }

    def __init__(self, transport: Optional[HttpTransport] = None, region: Optional[str] = None) -> None:
        super().__init__(transport=transport)
        override = os.environ.get("DASHSCOPE_BASE_URL", "").strip()
        if override:
            self.base_url = override.rstrip("/")
        else:
            reg = (region or os.environ.get("DASHSCOPE_REGION", "intl")).strip().lower()
            self.base_url = self.REGION_ENDPOINTS.get(reg, self.REGION_ENDPOINTS["intl"])
