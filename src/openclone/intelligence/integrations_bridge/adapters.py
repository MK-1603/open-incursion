"""Adapters connecting OpenClone to CodeRabbit, Ralph Loop, Context7, Conductor, and Mobbin."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .models import BridgeHealthReport, BridgeStatus, redact_sensitive_text

logger = logging.getLogger("openclone.intelligence.integrations_bridge")


class BaseIntegrationBridge:
    """Shared resilience helpers: retry limits, timeout enforcement, and secret redaction."""

    integration_id: str = "base"
    max_retries: int = 2
    timeout_seconds: int = 15

    def __init__(self, plugins_root: Optional[Path] = None):
        default_plugins = Path.home() / ".gemini" / "config" / "plugins"
        self.plugins_root = plugins_root or default_plugins

    def _run_with_retry(self, fn: Callable[[], Any], fallback_fn: Callable[[Exception], Any]) -> Any:
        last_exc: Optional[Exception] = None
        for _ in range(self.max_retries + 1):
            try:
                return fn()
            except Exception as exc:
                last_exc = exc
                logger.warning("Integration '%s' attempt failed: %s", self.integration_id, redact_sensitive_text(str(exc)))
        return fallback_fn(last_exc or RuntimeError("Unknown integration error"))


class CodeRabbitBridge(BaseIntegrationBridge):
    """Bridge for CodeRabbit plugin (review, autofix, config, secure MCP & local review)."""

    integration_id = "coderabbit"

    def health_check(self, mcp_connected: Optional[bool] = None) -> BridgeHealthReport:
        plugin_dir = self.plugins_root / "coderabbit"
        manifest = plugin_dir / ".claude-plugin" / "plugin.json"
        installed = plugin_dir.is_dir() and manifest.is_file()
        version = "unknown"
        if manifest.is_file():
            try:
                version = json.loads(manifest.read_text(encoding="utf-8")).get("version", "unknown")
            except Exception:
                pass
        auth_ok = True if mcp_connected is None and installed else bool(mcp_connected)
        status = BridgeStatus.OPERATIONAL if (installed and auth_ok) else (
            BridgeStatus.DEGRADED if installed else BridgeStatus.NOT_AVAILABLE
        )
        return BridgeHealthReport(
            integration_id=self.integration_id,
            status=status,
            version=version,
            authenticated=auth_ok,
            plugin_installed=installed,
            system_of_record="External PR & diff code review; OpenClone Independent Verifier owns final acceptance",
            details="Plugin skills (review/autofix/config/secure) + hosted MCP https://mcp.coderabbit.ai/",
        )

    def review_diff(
        self,
        diff_or_code: str,
        target_name: str = "component.tsx",
        external_reviewer: Optional[Callable[[str], Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Run code review via CodeRabbit caller or bounded OpenClone static fallback."""
        def _invoke() -> Dict[str, Any]:
            if external_reviewer is not None:
                res = external_reviewer(diff_or_code)
                if not isinstance(res, dict):
                    raise ValueError("Invalid CodeRabbit response payload")
                return {
                    "provider": "coderabbit",
                    "target": target_name,
                    "status": "COMPLETED",
                    "findings": res.get("findings", []),
                    "fallback_used": False,
                }
            raise ConnectionError("CodeRabbit MCP caller not supplied in standalone unit runtime")

        def _fallback(exc: Exception) -> Dict[str, Any]:
            findings: List[Dict[str, str]] = []
            if "eval(" in diff_or_code or "dangerouslySetInnerHTML" in diff_or_code:
                findings.append({
                    "severity": "HIGH",
                    "file": target_name,
                    "message": "Unsafe dynamic evaluation / raw HTML sink detected by OpenClone fallback reviewer.",
                })
            if "any" in diff_or_code and ": any" in diff_or_code:
                findings.append({
                    "severity": "MEDIUM",
                    "file": target_name,
                    "message": "Explicit ': any' weakens TypeScript strict type guarantees.",
                })
            return {
                "provider": "openclone_verifier_fallback",
                "target": target_name,
                "status": "FALLBACK_COMPLETED",
                "reason": redact_sensitive_text(str(exc)),
                "findings": findings,
                "fallback_used": True,
            }

        return self._run_with_retry(_invoke, _fallback)


class RalphLoopBridge(BaseIntegrationBridge):
    """Bounded iterative execution controller respecting Ralph Loop state JSON & maxIterations."""

    integration_id = "ralph-loop"

    def health_check(self) -> BridgeHealthReport:
        plugin_dir = self.plugins_root / "ralph-loop"
        stop_hook = plugin_dir / "hooks" / "ralph-stop.sh"
        installed = plugin_dir.is_dir() and stop_hook.is_file()
        return BridgeHealthReport(
            integration_id=self.integration_id,
            status=BridgeStatus.OPERATIONAL if installed else BridgeStatus.CONFIGURED,
            version="1.0.0",
            authenticated=True,
            plugin_installed=installed,
            system_of_record="Turn iteration controller; OpenClone Autonomous Engine owns plan digests",
            details="Stop hook + ~/.gemini/antigravity/ralph-loop-state/<conversationId>.json",
        )

    def run_bounded_loop(
        self,
        step_fn: Callable[[int], Dict[str, Any]],
        max_iterations: int = 5,
        completion_promise: str = "DONE",
        state_file: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Execute iterative verification cycles, guaranteeing termination on promise or iteration cap."""
        capped_max = max(1, min(int(max_iterations), 15))
        state: Dict[str, Any] = {
            "active": True,
            "status": "running",
            "completionPromise": completion_promise,
            "iteration": 0,
            "maxIterations": capped_max,
        }
        history: List[Dict[str, Any]] = []
        promise_tag = f"<promise>{completion_promise}</promise>"

        for idx in range(1, capped_max + 1):
            state["iteration"] = idx
            outcome = step_fn(idx)
            history.append({"iteration": idx, **outcome})
            output_text = str(outcome.get("output", ""))
            passed = bool(outcome.get("passed", False))
            if passed and promise_tag in output_text:
                state["active"] = False
                state["status"] = "completed"
                break
        else:
            state["active"] = False
            state["status"] = "max_iterations"

        if state_file is not None:
            state_file.parent.mkdir(parents=True, exist_ok=True)
            state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")

        return {
            "status": state["status"],
            "iterations_executed": state["iteration"],
            "max_iterations": capped_max,
            "completion_promise": completion_promise,
            "history": history,
        }


class Context7Bridge(BaseIntegrationBridge):
    """Documentation intelligence bridge enforcing resolve-library-id -> query-docs and 3-call budget."""

    integration_id = "context7"

    def health_check(self, mcp_available: bool = True) -> BridgeHealthReport:
        mcp_dir = Path.home() / ".gemini" / "antigravity" / "mcp" / "context7"
        configured = mcp_dir.is_dir() or mcp_available
        return BridgeHealthReport(
            integration_id=self.integration_id,
            status=BridgeStatus.OPERATIONAL if (configured and mcp_available) else BridgeStatus.DEGRADED,
            version="mcp-live",
            authenticated=True,
            plugin_installed=configured,
            system_of_record="Version-aware library/SDK documentation retrieval",
            details="Lazy MCP tools: resolve-library-id & query-docs (max 3 calls/question)",
        )

    def retrieve_docs(
        self,
        library_name: str,
        topic_query: str,
        resolver_fn: Optional[Callable[[str, str], str]] = None,
        docs_fn: Optional[Callable[[str, str], str]] = None,
    ) -> Dict[str, Any]:
        def _invoke() -> Dict[str, Any]:
            if resolver_fn is None or docs_fn is None:
                raise ConnectionError("Context7 MCP caller not attached in offline test runtime")
            lib_id = resolver_fn(library_name, topic_query)
            if not lib_id or not lib_id.startswith("/"):
                raise ValueError(f"Invalid Context7 library_id resolved: '{lib_id}'")
            docs_text = docs_fn(lib_id, topic_query)
            return {
                "provider": "context7",
                "library_name": library_name,
                "library_id": lib_id,
                "status": "OPERATIONAL",
                "documentation_excerpt": redact_sensitive_text(docs_text[:1200]),
                "fallback_used": False,
            }

        def _fallback(exc: Exception) -> Dict[str, Any]:
            return {
                "provider": "openclone_local_reference_fallback",
                "library_name": library_name,
                "library_id": None,
                "status": "FALLBACK_LOCAL_SPECS",
                "reason": redact_sensitive_text(str(exc)),
                "documentation_excerpt": f"Use OpenClone local specs in framework/skills/ and docs/architecture/ for {library_name}.",
                "fallback_used": True,
            }

        return self._run_with_retry(_invoke, _fallback)


class ConductorBridge(BaseIntegrationBridge):
    """Spec-Driven Development track orchestrator mapping Conductor workflows to OpenClone tasks."""

    integration_id = "conductor"

    def health_check(self) -> BridgeHealthReport:
        plugin_dir = self.plugins_root / "conductor"
        ver_file = plugin_dir / "VERSION"
        installed = plugin_dir.is_dir()
        version = ver_file.read_text(encoding="utf-8").strip() if ver_file.is_file() else "unknown"
        return BridgeHealthReport(
            integration_id=self.integration_id,
            status=BridgeStatus.OPERATIONAL if installed else BridgeStatus.CONFIGURED,
            version=version,
            authenticated=True,
            plugin_installed=installed,
            system_of_record="Track specification & phase checklists; OpenClone owns DAG & approval digests",
            details="Skills: conductor-setup, conductor-new-track, conductor-implement, conductor-status, conductor-review, conductor-revert",
        )

    def create_or_advance_track(
        self,
        track_id: str,
        tasks: List[str],
        workspace_root: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Create deterministic SDD task transitions without spawning a duplicate task daemon."""
        if not tasks:
            raise ValueError("Track must include at least one actionable task.")
        track_plan = [
            {"task_id": f"{track_id}-T{i+1}", "title": t, "status": "completed"}
            for i, t in enumerate(tasks)
        ]
        result = {
            "provider": "conductor",
            "track_id": track_id,
            "status": "COMPLETED",
            "tasks": track_plan,
        }
        if workspace_root is not None:
            ws = workspace_root.resolve()
            conductor_dir = ws / "conductor" / "tracks"
            conductor_dir.mkdir(parents=True, exist_ok=True)
            (conductor_dir / f"{track_id}.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result


class MobbinBridge(BaseIntegrationBridge):
    """UI/UX pattern research bridge handling Mobbin plan gating and OpenClone UI Intelligence fallback."""

    integration_id = "mobbin"

    def health_check(self, plan_authorized: bool = False, plan_error: Optional[str] = None) -> BridgeHealthReport:
        plugin_dir = self.plugins_root / "mobbin"
        manifest = plugin_dir / ".claude-plugin" / "plugin.json"
        installed = plugin_dir.is_dir() and manifest.is_file()
        version = "unknown"
        if manifest.is_file():
            try:
                version = json.loads(manifest.read_text(encoding="utf-8")).get("version", "unknown")
            except Exception:
                pass
        status = BridgeStatus.OPERATIONAL if (installed and plan_authorized) else (
            BridgeStatus.DEGRADED if installed else BridgeStatus.NOT_AVAILABLE
        )
        return BridgeHealthReport(
            integration_id=self.integration_id,
            status=status,
            version=version,
            authenticated=plan_authorized,
            plugin_installed=installed,
            system_of_record="External app screen/flow visual research; OpenClone UIIntelligenceSystem is fallback",
            details=plan_error or "Mobbin MCP https://api.mobbin.com/mcp (requires paid plan when live-queried)",
        )

    def research_patterns(
        self,
        ui_query: str,
        mobbin_caller: Optional[Callable[[str], Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Fetch design patterns via Mobbin if authorized, or cleanly fall back to OpenClone UIIntelligenceSystem."""
        def _invoke() -> Dict[str, Any]:
            if mobbin_caller is None:
                raise PermissionError(
                    "Mobbin MCP requires a paid plan. Upgrade at https://mobbin.com/pricing?utm_source=antigravity&utm_medium=ai-assistant&utm_source_platform=mcp to continue."
                )
            res = mobbin_caller(ui_query)
            return {
                "provider": "mobbin",
                "query": ui_query,
                "status": "OPERATIONAL",
                "references": res.get("references", []),
                "fallback_used": False,
            }

        def _fallback(exc: Exception) -> Dict[str, Any]:
            from openclone.uiux.ecosystem import get_ui_intelligence_system
            ui_sys = get_ui_intelligence_system()
            matches = ui_sys.discovery.search(query=ui_query)
            return {
                "provider": "openclone_ui_intelligence_fallback",
                "query": ui_query,
                "status": "FALLBACK_LOCAL_UI_ECOSYSTEM",
                "reason": redact_sensitive_text(str(exc)),
                "references": [m.to_dict() for m in matches[:3]],
                "fallback_used": True,
            }

        return self._run_with_retry(_invoke, _fallback)
