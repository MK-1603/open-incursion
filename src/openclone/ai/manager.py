"""Centralized AI Provider Registry, Health Checker, Model Router, Execution Engine, and Usage Tracker."""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.ai.adapters import (
    AnthropicAdapter,
    GeminiAdapter,
    HttpTransport,
    KimiAdapter,
    OpenAIAdapter,
    ProviderAdapter,
    QwenAdapter,
)
from src.openclone.ai.credentials import ProviderCredentialManager
from src.openclone.ai.models import AIProviderState, ProviderResponse, UsageRecord


class AIProviderRegistry:
    def __init__(self, transport: Optional[HttpTransport] = None) -> None:
        self._adapters: Dict[str, ProviderAdapter] = {
            "openai": OpenAIAdapter(transport=transport),
            "claude": AnthropicAdapter(transport=transport),
            "gemini": GeminiAdapter(transport=transport),
            "kimi": KimiAdapter(transport=transport),
            "qwen": QwenAdapter(transport=transport),
        }

    def get(self, provider: str) -> Optional[ProviderAdapter]:
        norm = ProviderCredentialManager.normalize_provider(provider)
        return self._adapters.get(norm)

    def list_ids(self) -> List[str]:
        return list(self._adapters.keys())

    def all(self) -> Dict[str, ProviderAdapter]:
        return dict(self._adapters)


class ModelRegistry:
    DEFAULT_MODELS: Dict[str, str] = {
        "openai": "gpt-4.1-mini",
        "claude": "claude-3-5-sonnet-latest",
        "gemini": "gemini-2.5-flash",
        "kimi": "moonshot-v1-8k",
        "qwen": "qwen-plus",
    }

    def __init__(self) -> None:
        self._selected: Dict[str, str] = dict(self.DEFAULT_MODELS)
        self._discovered: Dict[str, List[str]] = {}

    def get_model(self, provider: str) -> str:
        p = ProviderCredentialManager.normalize_provider(provider)
        return self._selected.get(p, self.DEFAULT_MODELS.get(p, ""))

    def set_model(self, provider: str, model: str) -> None:
        p = ProviderCredentialManager.normalize_provider(provider)
        self._selected[p] = model.strip()

    def set_discovered(self, provider: str, models: List[str]) -> None:
        p = ProviderCredentialManager.normalize_provider(provider)
        self._discovered[p] = list(models)

    def get_discovered(self, provider: str) -> List[str]:
        p = ProviderCredentialManager.normalize_provider(provider)
        return list(self._discovered.get(p, []))


class ModelRouter:
    """Task-based routing with user-configurable overrides."""

    TASK_CATEGORIES = (
        "brainstorming",
        "technical-research",
        "architecture-design",
        "software-implementation",
        "code-review",
        "documentation",
        "debugging",
        "security-review",
        "testing",
        "data-analysis",
    )

    def __init__(self, default_provider: str = "openai") -> None:
        self.default_provider = ProviderCredentialManager.normalize_provider(default_provider)
        self.task_overrides: Dict[str, str] = {}

    def resolve(self, explicit_provider: Optional[str] = None, task_category: Optional[str] = None) -> str:
        if explicit_provider:
            return ProviderCredentialManager.normalize_provider(explicit_provider)
        if task_category and task_category.lower() in self.task_overrides:
            return self.task_overrides[task_category.lower()]
        return self.default_provider


class AIUsageTracker:
    def __init__(self) -> None:
        self._records: Dict[str, UsageRecord] = {}

    def record(self, resp: ProviderResponse) -> None:
        key = f"{resp.provider}:{resp.model}"
        rec = self._records.get(key)
        if rec is None:
            rec = UsageRecord(provider=resp.provider, model=resp.model)
            self._records[key] = rec
        rec.requests += 1
        if not resp.ok:
            rec.failures += 1
        rec.input_tokens += resp.input_tokens
        rec.output_tokens += resp.output_tokens
        rec.total_tokens += resp.total_tokens
        rec.total_duration_ms = round(rec.total_duration_ms + resp.duration_ms, 2)
        rec.last_used = time.time()

    def summary(self) -> List[Dict[str, Any]]:
        return [r.to_dict() for r in self._records.values()]


class AIExecutionHistory:
    def __init__(self) -> None:
        self._entries: List[Dict[str, Any]] = []

    def append(self, entry: Dict[str, Any]) -> None:
        self._entries.append({"timestamp": time.time(), **entry})

    def list(self, limit: int = 25) -> List[Dict[str, Any]]:
        return self._entries[-limit:]


class ProviderHealthChecker:
    def __init__(self, registry: AIProviderRegistry, creds: ProviderCredentialManager) -> None:
        self.registry = registry
        self.creds = creds
        self._last_states: Dict[str, str] = {}

    def status(self, provider: str, probe: bool = False, timeout: float = 10.0) -> Dict[str, Any]:
        p = ProviderCredentialManager.normalize_provider(provider)
        adapter = self.registry.get(p)
        if not adapter:
            return {"provider": p, "status": AIProviderState.UNAVAILABLE.value, "error": f"Unknown provider '{provider}'"}
        key, source = self.creds.get_key(p)
        if not key:
            self._last_states[p] = AIProviderState.NOT_CONFIGURED.value
            return {
                "provider": p,
                "name": adapter.display_name,
                "status": AIProviderState.NOT_CONFIGURED.value,
                "source": source,
                "detail": "API key not configured.",
            }
        if not probe:
            state = self._last_states.get(p, AIProviderState.NOT_TESTED.value)
            if state == AIProviderState.NOT_CONFIGURED.value:
                state = AIProviderState.CONFIGURED.value
            return {
                "provider": p,
                "name": adapter.display_name,
                "status": state,
                "source": source,
                "detail": "Credential present (connectivity not probed yet).",
            }
        res = adapter.test_connection(key, timeout=timeout)
        self._last_states[p] = res["status"]
        return {
            "provider": p,
            "name": adapter.display_name,
            "status": res["status"],
            "status_code": res.get("status_code", 0),
            "source": source,
            "detail": res.get("error") or "Connected and authenticated.",
        }


class ModelDiscoveryService:
    def __init__(self, registry: AIProviderRegistry, creds: ProviderCredentialManager, models: ModelRegistry) -> None:
        self.registry = registry
        self.creds = creds
        self.models = models

    def discover(self, provider: str, timeout: float = 10.0) -> Dict[str, Any]:
        p = ProviderCredentialManager.normalize_provider(provider)
        adapter = self.registry.get(p)
        if not adapter:
            return {"provider": p, "ok": False, "models": [], "error": f"Unknown provider '{provider}'"}
        key, _ = self.creds.get_key(p)
        if not key:
            return {"provider": p, "ok": False, "models": [self.models.get_model(p)], "error": "NOT_CONFIGURED"}
        found = adapter.list_models(key, timeout=timeout)
        if found:
            self.models.set_discovered(p, found)
        return {"provider": p, "ok": len(found) > 0, "models": found or [self.models.get_model(p)]}


class AIExecutionEngine:
    def __init__(
        self,
        registry: AIProviderRegistry,
        creds: ProviderCredentialManager,
        models: ModelRegistry,
        router: ModelRouter,
        usage: AIUsageTracker,
        history: AIExecutionHistory,
    ) -> None:
        self.registry = registry
        self.creds = creds
        self.models = models
        self.router = router
        self.usage = usage
        self.history = history

    def ask(
        self,
        prompt: str,
        *,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        task_category: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 1,
    ) -> ProviderResponse:
        target = self.router.resolve(provider, task_category)
        adapter = self.registry.get(target)
        if not adapter:
            resp = ProviderResponse(provider=target, model="", ok=False, error=f"Unknown provider '{target}'", status=AIProviderState.UNAVAILABLE.value)
            self.usage.record(resp)
            self.history.append({"action": "ask", **resp.to_dict()})
            return resp
        mdl = model or self.models.get_model(target)
        key, _ = self.creds.get_key(target)
        if not key:
            resp = ProviderResponse(
                provider=target,
                model=mdl,
                ok=False,
                error=f"Missing API key for '{target}'. Configure via `ai setup {target}` or environment variable.",
                status=AIProviderState.NOT_CONFIGURED.value,
            )
            self.usage.record(resp)
            self.history.append({"action": "ask", **resp.to_dict()})
            return resp
        resp = adapter.generate(key, prompt, model=mdl, timeout=timeout, max_retries=max_retries)
        self.usage.record(resp)
        self.history.append({"action": "ask", "provider": resp.provider, "model": resp.model, "ok": resp.ok, "status": resp.status, "duration_ms": resp.duration_ms, "error": resp.error})
        return resp

    def compare(
        self,
        prompt: str,
        *,
        providers: Optional[List[str]] = None,
        timeout: float = 30.0,
        max_workers: int = 5,
    ) -> Dict[str, Any]:
        targets = providers or self.registry.list_ids()
        results: List[ProviderResponse] = []
        with ThreadPoolExecutor(max_workers=min(max_workers, max(1, len(targets)))) as pool:
            futs = {pool.submit(self.ask, prompt, provider=p, timeout=timeout): p for p in targets}
            for fut in as_completed(futs):
                results.append(fut.result())

        results.sort(key=lambda r: r.provider)
        succeeded = [r for r in results if r.ok]
        failed = [r for r in results if not r.ok]
        return {
            "prompt": prompt,
            "total_providers": len(results),
            "succeeded_count": len(succeeded),
            "failed_count": len(failed),
            "responses": [r.to_dict() for r in results],
            "failures": [{"provider": r.provider, "status": r.status, "error": r.error} for r in failed],
        }


class AIProviderManager:
    """Unified facade owning registry, credentials, health, models, router, execution, usage, and history."""

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        transport: Optional[HttpTransport] = None,
        keyring_backend: Optional[object] = None,
    ) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.config_path = self.workspace_root / ".openclone" / "ai_config.json"
        self.registry = AIProviderRegistry(transport=transport)
        self.credentials = ProviderCredentialManager(keyring_backend=keyring_backend)
        self.models = ModelRegistry()
        self.router = ModelRouter()
        self.usage = AIUsageTracker()
        self.history = AIExecutionHistory()
        self.health = ProviderHealthChecker(self.registry, self.credentials)
        self.discovery = ModelDiscoveryService(self.registry, self.credentials, self.models)
        self.execution = AIExecutionEngine(
            self.registry, self.credentials, self.models, self.router, self.usage, self.history
        )
        self._load_non_secret_config()

    def _load_non_secret_config(self) -> None:
        if not self.config_path.exists():
            return
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            if isinstance(data.get("default_provider"), str):
                self.router.default_provider = ProviderCredentialManager.normalize_provider(data["default_provider"])
            for p, m in (data.get("models") or {}).items():
                self.models.set_model(p, str(m))
        except Exception:
            pass

    def save_non_secret_config(self) -> None:
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "default_provider": self.router.default_provider,
            "models": {p: self.models.get_model(p) for p in self.registry.list_ids()},
        }
        self.config_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def set_default_provider(self, provider: str) -> str:
        norm = ProviderCredentialManager.normalize_provider(provider)
        if not self.registry.get(norm):
            raise ValueError(f"Unknown provider '{provider}'")
        self.router.default_provider = norm
        self.save_non_secret_config()
        return norm

    def list_status(self, probe: bool = False) -> List[Dict[str, Any]]:
        return [self.health.status(p, probe=probe) for p in self.registry.list_ids()]
