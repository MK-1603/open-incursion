"""AI provider registry and task router (MCP Doc 07).

Separates direct model inference connections from MCP tool connections and
from MCP-host-managed inference (such as ChatGPT acting as an MCP host).
"""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from threading import RLock
from typing import Any


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class ProviderRecord:
    """Metadata for a model-inference provider candidate."""

    provider_id: str
    display_name: str
    env_var_name: str
    connection_type: str = "model_inference"
    integration_approach: str = "Official API adapter"
    notes: str = ""
    region: str = "global"
    supports_direct_inference: bool = True

    def is_configured(self) -> bool:
        """Return True only when the provider's API key env var is non-empty."""
        return bool(os.environ.get(self.env_var_name, "").strip())

    def status(self) -> str:
        """Truthful configuration status; never fabricates connected."""
        return "configured" if self.is_configured() else "not_configured"

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "display_name": self.display_name,
            "connection_type": self.connection_type,
            "integration_approach": self.integration_approach,
            "env_var_name": self.env_var_name,
            "configured": self.is_configured(),
            "status": self.status(),
            "region": self.region,
            "supports_direct_inference": self.supports_direct_inference,
            "notes": self.notes,
        }


@dataclass(frozen=True)
class ModelRecord:
    """Verified capability and cost metadata for a provider model."""

    provider_id: str
    model_id: str
    version: str
    input_modalities: tuple[str, ...] = ("text",)
    output_modalities: tuple[str, ...] = ("text",)
    context_window: int = 128000
    supports_structured_output: bool = True
    supports_tool_calling: bool = True
    supports_streaming: bool = True
    region: str = "global"
    cost_per_1m_input_usd: float = 0.0
    cost_per_1m_output_usd: float = 0.0
    cost_effective_date: str = "2026-01-01"
    rate_limit_rpm: int = 60
    data_handling_terms_ref: str = "provider-standard-api-terms"
    verification_source: str = "catalog_baseline"
    verified_at: str = "2026-01-01T00:00:00Z"
    health_status: str = "not_configured"
    latency_tier: str = "standard"

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["input_modalities"] = list(self.input_modalities)
        data["output_modalities"] = list(self.output_modalities)
        return data


@dataclass(frozen=True)
class RoutingRequest:
    """Inputs for capability-, privacy-, and policy-aware model routing."""

    task_category: str = "planning"
    required_capabilities: tuple[str, ...] = ()
    input_modality: str = "text"
    output_modality: str = "text"
    min_context_window: int = 8192
    requires_structured_output: bool = False
    requires_tool_calling: bool = False
    requires_streaming: bool = False
    privacy_classification: str = "standard"
    preferred_provider: str | None = None
    max_cost_per_1m_input_usd: float | None = None
    allow_unconfigured_dry_run: bool = False


@dataclass
class RoutingDecision:
    """Structured outcome of routing a task to an eligible model."""

    status: str
    selected_provider_id: str | None
    selected_model_id: str | None
    fallback_chain: list[dict[str, str]] = field(default_factory=list)
    reason: str = ""
    privacy_policy_applied: str = "standard"
    usage_metadata: dict[str, Any] = field(default_factory=dict)
    decided_at: str = field(default_factory=_utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "selected_provider_id": self.selected_provider_id,
            "selected_model_id": self.selected_model_id,
            "fallback_chain": list(self.fallback_chain),
            "reason": self.reason,
            "privacy_policy_applied": self.privacy_policy_applied,
            "usage_metadata": dict(self.usage_metadata),
            "decided_at": self.decided_at,
        }


def _default_providers() -> list[ProviderRecord]:
    return [
        ProviderRecord(
            provider_id="openai",
            display_name="OpenAI",
            env_var_name="OPENAI_API_KEY",
            notes="Optional direct inference. Distinct from ChatGPT as an MCP host.",
        ),
        ProviderRecord(
            provider_id="anthropic",
            display_name="Anthropic",
            env_var_name="ANTHROPIC_API_KEY",
            notes="Optional direct inference via official Anthropic API.",
        ),
        ProviderRecord(
            provider_id="gemini",
            display_name="Google Gemini",
            env_var_name="GEMINI_API_KEY",
            notes="Optional direct inference via official Gemini API.",
        ),
        ProviderRecord(
            provider_id="xai",
            display_name="xAI",
            env_var_name="XAI_API_KEY",
            notes="Optional direct inference; verify current model/API capabilities.",
        ),
        ProviderRecord(
            provider_id="perplexity",
            display_name="Perplexity",
            env_var_name="PERPLEXITY_API_KEY",
            notes="Research-oriented tasks where supported.",
        ),
        ProviderRecord(
            provider_id="deepseek",
            display_name="DeepSeek",
            env_var_name="DEEPSEEK_API_KEY",
            notes="Verify model and structured-output support before enabling.",
        ),
        ProviderRecord(
            provider_id="mistral",
            display_name="Mistral",
            env_var_name="MISTRAL_API_KEY",
            notes="Verify current model capabilities before enabling.",
        ),
        ProviderRecord(
            provider_id="zai",
            display_name="Z.ai / GLM",
            env_var_name="ZAI_API_KEY",
            notes="Verify region and API support before enabling.",
        ),
        ProviderRecord(
            provider_id="qwen",
            display_name="Alibaba Cloud / Qwen",
            env_var_name="QWEN_API_KEY",
            notes="Verify deployment and model options before enabling.",
        ),
    ]


def _default_models() -> list[ModelRecord]:
    return [
        ModelRecord(
            provider_id="openai",
            model_id="gpt-4.1",
            version="2025-04-14",
            input_modalities=("text", "image"),
            output_modalities=("text",),
            context_window=1000000,
            supports_structured_output=True,
            supports_tool_calling=True,
            supports_streaming=True,
            cost_per_1m_input_usd=2.0,
            cost_per_1m_output_usd=8.0,
            rate_limit_rpm=500,
            latency_tier="fast",
        ),
        ModelRecord(
            provider_id="anthropic",
            model_id="claude-sonnet-4",
            version="20250514",
            input_modalities=("text", "image"),
            output_modalities=("text",),
            context_window=200000,
            supports_structured_output=True,
            supports_tool_calling=True,
            supports_streaming=True,
            cost_per_1m_input_usd=3.0,
            cost_per_1m_output_usd=15.0,
            rate_limit_rpm=400,
            latency_tier="standard",
        ),
        ModelRecord(
            provider_id="gemini",
            model_id="gemini-2.5-pro",
            version="2025-05",
            input_modalities=("text", "image", "audio"),
            output_modalities=("text",),
            context_window=1000000,
            supports_structured_output=True,
            supports_tool_calling=True,
            supports_streaming=True,
            cost_per_1m_input_usd=1.25,
            cost_per_1m_output_usd=10.0,
            rate_limit_rpm=300,
            latency_tier="standard",
        ),
        ModelRecord(
            provider_id="deepseek",
            model_id="deepseek-chat",
            version="v3",
            input_modalities=("text",),
            output_modalities=("text",),
            context_window=64000,
            supports_structured_output=True,
            supports_tool_calling=True,
            supports_streaming=True,
            cost_per_1m_input_usd=0.27,
            cost_per_1m_output_usd=1.10,
            rate_limit_rpm=120,
            latency_tier="fast",
        ),
        ModelRecord(
            provider_id="mistral",
            model_id="mistral-large-latest",
            version="2411",
            input_modalities=("text",),
            output_modalities=("text",),
            context_window=128000,
            supports_structured_output=True,
            supports_tool_calling=True,
            supports_streaming=True,
            cost_per_1m_input_usd=2.0,
            cost_per_1m_output_usd=6.0,
            rate_limit_rpm=150,
            latency_tier="standard",
        ),
        ModelRecord(
            provider_id="perplexity",
            model_id="sonar-pro",
            version="2025",
            input_modalities=("text",),
            output_modalities=("text",),
            context_window=128000,
            supports_structured_output=False,
            supports_tool_calling=False,
            supports_streaming=True,
            cost_per_1m_input_usd=3.0,
            cost_per_1m_output_usd=15.0,
            rate_limit_rpm=60,
            latency_tier="standard",
        ),
        ModelRecord(
            provider_id="xai",
            model_id="grok-3",
            version="2025",
            input_modalities=("text",),
            output_modalities=("text",),
            context_window=131072,
            supports_structured_output=True,
            supports_tool_calling=True,
            supports_streaming=True,
            cost_per_1m_input_usd=3.0,
            cost_per_1m_output_usd=15.0,
            rate_limit_rpm=120,
            latency_tier="standard",
        ),
        ModelRecord(
            provider_id="zai",
            model_id="glm-4-plus",
            version="2025",
            input_modalities=("text",),
            output_modalities=("text",),
            context_window=128000,
            supports_structured_output=True,
            supports_tool_calling=True,
            supports_streaming=True,
            region="apac",
            cost_per_1m_input_usd=0.70,
            cost_per_1m_output_usd=0.70,
            rate_limit_rpm=100,
            latency_tier="standard",
        ),
        ModelRecord(
            provider_id="qwen",
            model_id="qwen-max",
            version="2025",
            input_modalities=("text",),
            output_modalities=("text",),
            context_window=128000,
            supports_structured_output=True,
            supports_tool_calling=True,
            supports_streaming=True,
            region="apac",
            cost_per_1m_input_usd=1.60,
            cost_per_1m_output_usd=6.40,
            rate_limit_rpm=100,
            latency_tier="standard",
        ),
    ]


class AiProviderRegistry:
    """Registry of model-inference providers and verified model capabilities."""

    def __init__(self, load_defaults: bool = True) -> None:
        self._lock = RLock()
        self._providers: dict[str, ProviderRecord] = {}
        self._models: dict[tuple[str, str], ModelRecord] = {}
        if load_defaults:
            for provider in _default_providers():
                self._providers[provider.provider_id] = provider
            for model in _default_models():
                self._models[(model.provider_id, model.model_id)] = model

    def register_provider(self, provider: ProviderRecord) -> None:
        with self._lock:
            self._providers[provider.provider_id] = provider

    def register_model(self, model: ModelRecord) -> None:
        with self._lock:
            self._models[(model.provider_id, model.model_id)] = model

    def get_provider(self, provider_id: str) -> ProviderRecord | None:
        with self._lock:
            return self._providers.get(provider_id)

    def get_model(self, provider_id: str, model_id: str) -> ModelRecord | None:
        with self._lock:
            return self._models.get((provider_id, model_id))

    def list_providers(self) -> list[dict[str, Any]]:
        with self._lock:
            return [p.to_dict() for p in self._providers.values()]

    def list_models(self, provider_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            models = []
            for model in self._models.values():
                if provider_id is not None and model.provider_id != provider_id:
                    continue
                provider = self._providers.get(model.provider_id)
                item = model.to_dict()
                if provider is not None:
                    item["health_status"] = provider.status()
                models.append(item)
            return models

    @staticmethod
    def host_vs_api_distinction() -> dict[str, Any]:
        """Explicit architectural distinction between MCP hosts and direct API inference."""
        return {
            "chatgpt_as_mcp_host": {
                "connection_type": "mcp_host",
                "requires_openai_api_key": False,
                "inference_managed_by": "ChatGPT host",
                "description": (
                    "ChatGPT connects to Open Incursion's MCP server using host-managed "
                    "inference; no direct OpenAI API key is required."
                ),
            },
            "openai_api_direct": {
                "connection_type": "model_inference",
                "requires_openai_api_key": True,
                "inference_managed_by": "Open Incursion AI Task Router",
                "description": (
                    "Open Incursion calls OpenAI's official API directly for autonomous "
                    "provider inference; requires OPENAI_API_KEY and provider billing."
                ),
            },
        }

    def snapshot(self) -> dict[str, Any]:
        providers = self.list_providers()
        configured_count = sum(1 for p in providers if p["configured"])
        return {
            "providers": providers,
            "models": self.list_models(),
            "summary": {
                "total_providers": len(providers),
                "configured_providers": configured_count,
                "unconfigured_providers": len(providers) - configured_count,
                "total_models": len(self._models),
            },
            "host_vs_api": self.host_vs_api_distinction(),
        }


class AiTaskRouter:
    """Capability-, privacy-, and fallback-aware AI task router."""

    MAX_FALLBACKS = 2

    def __init__(self, registry: AiProviderRegistry | None = None) -> None:
        self.registry = registry or AiProviderRegistry()
        self._lock = RLock()
        self._usage_log: list[dict[str, Any]] = []

    def route(self, request: RoutingRequest) -> RoutingDecision:
        """Select primary model and bounded fallback chain for the given task."""
        if request.privacy_classification == "local_only":
            return RoutingDecision(
                status="blocked_policy",
                selected_provider_id=None,
                selected_model_id=None,
                reason="Privacy policy 'local_only' forbids external cloud model APIs.",
                privacy_policy_applied=request.privacy_classification,
            )

        eligible: list[tuple[tuple[int, float, int], ModelRecord]] = []
        with self.registry._lock:
            models = list(self.registry._models.values())
            providers = dict(self.registry._providers)

        for model in models:
            provider = providers.get(model.provider_id)
            if provider is None or not provider.supports_direct_inference:
                continue
            if not request.allow_unconfigured_dry_run and not provider.is_configured():
                continue
            if request.input_modality not in model.input_modalities:
                continue
            if request.output_modality not in model.output_modalities:
                continue
            if model.context_window < request.min_context_window:
                continue
            if request.requires_structured_output and not model.supports_structured_output:
                continue
            if request.requires_tool_calling and not model.supports_tool_calling:
                continue
            if request.requires_streaming and not model.supports_streaming:
                continue
            if (
                request.max_cost_per_1m_input_usd is not None
                and model.cost_per_1m_input_usd > request.max_cost_per_1m_input_usd
            ):
                continue
            if "structured_output" in request.required_capabilities and not model.supports_structured_output:
                continue
            if "tool_calling" in request.required_capabilities and not model.supports_tool_calling:
                continue
            if "streaming" in request.required_capabilities and not model.supports_streaming:
                continue

            preference_rank = 0 if request.preferred_provider == model.provider_id else 1
            score = (
                preference_rank,
                model.cost_per_1m_input_usd,
                -model.context_window,
            )
            eligible.append((score, model))

        if not eligible:
            has_any_configured = any(p.is_configured() for p in providers.values())
            if not has_any_configured and not request.allow_unconfigured_dry_run:
                return RoutingDecision(
                    status="blocked_configuration_needed",
                    selected_provider_id=None,
                    selected_model_id=None,
                    reason=(
                        "No AI provider API keys are configured in environment variables. "
                        "Configure a provider key or use an MCP host such as ChatGPT."
                    ),
                    privacy_policy_applied=request.privacy_classification,
                )
            return RoutingDecision(
                status="no_eligible_model",
                selected_provider_id=None,
                selected_model_id=None,
                reason="No registered model satisfies all task capability and cost constraints.",
                privacy_policy_applied=request.privacy_classification,
            )

        eligible.sort(key=lambda item: item[0])
        primary = eligible[0][1]
        fallbacks = [
            {"provider_id": m.provider_id, "model_id": m.model_id}
            for _, m in eligible[1 : 1 + self.MAX_FALLBACKS]
        ]

        return RoutingDecision(
            status="selected",
            selected_provider_id=primary.provider_id,
            selected_model_id=primary.model_id,
            fallback_chain=fallbacks,
            reason=f"Selected {primary.provider_id}/{primary.model_id} for {request.task_category}.",
            privacy_policy_applied=request.privacy_classification,
            usage_metadata={
                "estimated_cost_per_1m_input_usd": primary.cost_per_1m_input_usd,
                "estimated_cost_per_1m_output_usd": primary.cost_per_1m_output_usd,
                "context_window": primary.context_window,
                "dry_run": request.allow_unconfigured_dry_run,
            },
        )

    def record_usage(
        self,
        provider_id: str,
        model_id: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float,
        success: bool,
        error_category: str | None = None,
    ) -> dict[str, Any]:
        """Record execution usage and cost metadata without mutating agent state."""
        model = self.registry.get_model(provider_id, model_id)
        cost_usd = 0.0
        if model is not None:
            cost_usd = round(
                (max(0, input_tokens) / 1_000_000.0) * model.cost_per_1m_input_usd
                + (max(0, output_tokens) / 1_000_000.0) * model.cost_per_1m_output_usd,
                6,
            )
        entry = {
            "timestamp": _utc_now_iso(),
            "provider_id": provider_id,
            "model_id": model_id,
            "input_tokens": max(0, int(input_tokens)),
            "output_tokens": max(0, int(output_tokens)),
            "estimated_cost_usd": cost_usd,
            "latency_ms": round(float(latency_ms), 2),
            "success": bool(success),
            "error_category": error_category,
        }
        with self._lock:
            self._usage_log.append(entry)
        return dict(entry)

    def get_usage_summary(self) -> dict[str, Any]:
        with self._lock:
            entries = list(self._usage_log)
        return {
            "total_calls": len(entries),
            "successful_calls": sum(1 for e in entries if e["success"]),
            "total_input_tokens": sum(e["input_tokens"] for e in entries),
            "total_output_tokens": sum(e["output_tokens"] for e in entries),
            "total_estimated_cost_usd": round(sum(e["estimated_cost_usd"] for e in entries), 6),
            "recent_usage": entries[-20:],
        }


AiProviderRouter = AiTaskRouter
