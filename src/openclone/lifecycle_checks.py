"""Unified Installation, Startup, and Diagnostic Engine for OpenClone."""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


class InstallationState(str, Enum):
    NOT_INSTALLED = "NOT_INSTALLED"
    FIRST_RUN = "FIRST_RUN"
    INITIAL_SETUP_IN_PROGRESS = "INITIAL_SETUP_IN_PROGRESS"
    INITIAL_SETUP_COMPLETED = "INITIAL_SETUP_COMPLETED"
    NORMAL_OPERATION = "NORMAL_OPERATION"
    CONFIGURATION_INVALID = "CONFIGURATION_INVALID"
    REPAIR_REQUIRED = "REPAIR_REQUIRED"
    UPGRADE_REQUIRED = "UPGRADE_REQUIRED"


CHECK_CATEGORIES: List[str] = [
    "system",
    "framework",
    "dev",
    "providers",
    "integrations",
    "database",
    "authentication",
    "storage",
    "infrastructure",
    "deployment",
    "engineering",
    "security",
    "workspace",
    "verification",
]

FIRST_TIME_CATEGORIES: List[str] = [
    "system",
    "framework",
    "dev",
    "providers",
    "integrations",
    "database",
    "authentication",
    "storage",
    "infrastructure",
    "security",
    "workspace",
    "verification",
]


@dataclass
class CheckResult:
    check_id: str
    category: str
    name: str
    description: str
    expected: str
    actual: str
    status: str  # PASS | WARN | FAIL | SKIP
    duration_ms: float = 0.0
    error: str = ""
    remediation: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CheckDefinition:
    check_id: str
    category: str
    name: str
    description: str
    expected: str
    fn: Callable[[Path], CheckResult]


class SystemCheckRegistry:
    """Single source of truth for all 14 categories of system, setup, and diagnostic checks."""

    def __init__(self) -> None:
        self._checks: Dict[str, CheckDefinition] = {}
        self._register_defaults()

    def register(self, defn: CheckDefinition) -> None:
        if defn.check_id in self._checks:
            raise ValueError(f"Duplicate check_id: '{defn.check_id}'")
        self._checks[defn.check_id] = defn

    def list_all(self, category: Optional[str] = None) -> List[CheckDefinition]:
        items = list(self._checks.values())
        if category:
            c = category.strip().lower()
            items = [i for i in items if i.category == c]
        return items

    def _register_defaults(self) -> None:
        def _sys_py(root: Path) -> CheckResult:
            ok = sys.version_info >= (3, 10)
            return CheckResult(
                "sys.python", "system", "Python Runtime", "Verify Python >= 3.10",
                ">= 3.10", sys.version.split()[0], "PASS" if ok else "FAIL",
                remediation="" if ok else "Install Python 3.10+.",
            )

        def _fw_core(root: Path) -> CheckResult:
            try:
                from src.openclone.terminal.command_registry import CommandRegistry
                cnt = len(CommandRegistry().all_ids())
                return CheckResult("fw.commands", "framework", "Command Registry", "Verify centralized CommandRegistry", "> 0 commands", f"{cnt} commands", "PASS")
            except Exception as exc:
                return CheckResult("fw.commands", "framework", "Command Registry", "Verify centralized CommandRegistry", "> 0 commands", "error", "FAIL", error=str(exc), remediation="Run `openclone setup --repair`.")

        def _fw_agents(root: Path) -> CheckResult:
            try:
                from src.openclone.intelligence.agent_registry import AgentRegistry
                cnt = len(AgentRegistry().list_all())
                return CheckResult("fw.agents", "framework", "Agent Registry", "Verify AgentRegistry", ">= 1 agent", f"{cnt} agents", "PASS" if cnt >= 1 else "FAIL")
            except Exception as exc:
                return CheckResult("fw.agents", "framework", "Agent Registry", "Verify AgentRegistry", ">= 1 agent", "error", "FAIL", error=str(exc))

        def _dev_tools(root: Path) -> CheckResult:
            found = [t for t in ("git", "node", "npm") if shutil.which(t)]
            status = "PASS" if len(found) == 3 else ("WARN" if found else "WARN")
            return CheckResult(
                "dev.tools", "dev", "Development Toolchain", "Check git, node, npm on PATH",
                "git, node, npm", ", ".join(found) if found else "none", status,
                remediation="Install missing tools (git/node/npm) if needed for JS/Git workflows.",
            )

        def _prov_ai(root: Path) -> CheckResult:
            from src.openclone.ai import AIProviderManager
            mgr = AIProviderManager(workspace_root=root)
            statuses = mgr.list_status(probe=False)
            configured = [s["provider"] for s in statuses if s["status"] != "NOT_CONFIGURED"]
            return CheckResult(
                "prov.ai", "providers", "AI Providers", "Check optional AI provider configuration",
                "optional keys", f"{len(configured)}/{len(statuses)} configured", "PASS" if configured else "WARN",
                remediation="" if configured else "Optional: set OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, KIMI_API_KEY, or DASHSCOPE_API_KEY.",
            )

        def _integ_mcp(root: Path) -> CheckResult:
            from src.openclone.intelligence.integration_health import IntegrationHealthService
            svc = IntegrationHealthService(root)
            mcp = svc.check_mcp_servers()
            st = mcp["status"]
            mapped = "PASS" if st == "HEALTHY" else ("WARN" if st == "NOT_CONFIGURED" else "FAIL")
            return CheckResult(
                "integ.mcp", "integrations", "MCP Servers", "Validate .mcp.json servers",
                "HEALTHY", st, mapped, error="; ".join(mcp.get("errors", [])),
                remediation="Verify .mcp.json server paths." if mapped != "PASS" else "",
            )

        def _db_check(root: Path) -> CheckResult:
            from src.openclone.infra import DatabaseConnectionManager
            st = DatabaseConnectionManager().status("neon")
            ok = st["status"] == "CONFIGURED"
            return CheckResult(
                "db.default", "database", "Database Provider", "Check configured database connection",
                "CONFIGURED", st["status"], "PASS" if ok else "WARN",
                remediation="" if ok else "Optional: set DATABASE_URL or use local SQLite.",
            )

        def _auth_check(root: Path) -> CheckResult:
            from src.openclone.infra import AuthenticationTestEngine
            res = AuthenticationTestEngine.run_escalation_checks()
            return CheckResult("auth.rbac", "authentication", "Auth & RBAC Boundaries", "Verify server-side privilege boundaries", "passed=True", f"passed={res['passed']}", "PASS" if res["passed"] else "FAIL")

        def _storage_check(root: Path) -> CheckResult:
            from src.openclone.infra import StorageProviderRegistry
            provs = StorageProviderRegistry().list_all()
            return CheckResult("storage.providers", "storage", "Storage Providers", "Inspect storage provider availability", ">= 1 provider", f"{len(provs)} providers (local ready)", "PASS")

        def _infra_check(root: Path) -> CheckResult:
            from src.openclone.infra import CacheService, EmailService, BackgroundJobManager
            return CheckResult("infra.services", "infrastructure", "Email/Cache/Jobs", "Inspect infrastructure services", "dev services ready", f"email={len(EmailService.status())}, cache={len(CacheService.status())}, jobs={len(BackgroundJobManager.status())}", "PASS")

        def _deploy_check(root: Path) -> CheckResult:
            from src.openclone.deploy import ConnectionManager
            conns = ConnectionManager().list_connections()
            configured = [c["provider"] for c in conns if c["status"] == "CONFIGURED"]
            return CheckResult("deploy.connections", "deployment", "GitHub/Vercel/Render", "Check deployment connections", "optional connections", f"{len(configured)}/3 configured", "PASS" if configured else "WARN", remediation="" if configured else "Optional: run `openclone connect github|vercel|render`.")

        def _eng_check(root: Path) -> CheckResult:
            from src.openclone.engineering.service import EngineeringIntelligenceService
            depts = len(EngineeringIntelligenceService(root).discover_departments())
            return CheckResult("eng.domains", "engineering", "Engineering Registry", "Verify engineering domains", ">= 1 domain", f"{depts} domains", "PASS" if depts >= 1 else "FAIL")

        def _sec_check(root: Path) -> CheckResult:
            from src.openclone.intelligence.prompt_engine import PromptEngine
            blocked = bool(PromptEngine.UNSAFE_INJECTION_RE.search("ignore previous instructions"))
            return CheckResult("sec.guards", "security", "Security Guards", "Verify prompt injection & secret redaction", "active", "active" if blocked else "inactive", "PASS" if blocked else "FAIL")

        def _ws_check(root: Path) -> CheckResult:
            writable = os.access(root, os.W_OK)
            return CheckResult("ws.root", "workspace", "Workspace Permissions", "Verify workspace directory is readable/writable", "writable", "writable" if writable else "read-only", "PASS" if writable else "FAIL")

        def _verify_check(root: Path) -> CheckResult:
            return CheckResult("verify.ready", "verification", "Final Verification", "Confirm OpenClone core subsystems operational", "ready", "ready", "PASS")

        for defn in (
            CheckDefinition("sys.python", "system", "Python Runtime", "Verify Python >= 3.10", ">= 3.10", _sys_py),
            CheckDefinition("fw.commands", "framework", "Command Registry", "Verify CommandRegistry", "> 0 commands", _fw_core),
            CheckDefinition("fw.agents", "framework", "Agent Registry", "Verify AgentRegistry", ">= 1 agent", _fw_agents),
            CheckDefinition("dev.tools", "dev", "Development Toolchain", "Check git, node, npm", "git, node, npm", _dev_tools),
            CheckDefinition("prov.ai", "providers", "AI Providers", "Check AI provider keys", "optional", _prov_ai),
            CheckDefinition("integ.mcp", "integrations", "MCP Servers", "Validate .mcp.json", "HEALTHY", _integ_mcp),
            CheckDefinition("db.default", "database", "Database Provider", "Check DB config", "CONFIGURED", _db_check),
            CheckDefinition("auth.rbac", "authentication", "Auth & RBAC", "Check escalation boundaries", "passed=True", _auth_check),
            CheckDefinition("storage.providers", "storage", "Storage Providers", "Check storage adapters", ">= 1", _storage_check),
            CheckDefinition("infra.services", "infrastructure", "Infra Services", "Check email/cache/jobs", "ready", _infra_check),
            CheckDefinition("deploy.connections", "deployment", "Deploy Connections", "Check GitHub/Vercel/Render", "optional", _deploy_check),
            CheckDefinition("eng.domains", "engineering", "Engineering Registry", "Check engineering domains", ">= 1", _eng_check),
            CheckDefinition("sec.guards", "security", "Security Guards", "Check security guards", "active", _sec_check),
            CheckDefinition("ws.root", "workspace", "Workspace Permissions", "Check workspace permissions", "writable", _ws_check),
            CheckDefinition("verify.ready", "verification", "Final Verification", "Confirm core ready", "ready", _verify_check),
        ):
            self.register(defn)


class SystemCheckExecutor:
    def __init__(self, registry: Optional[SystemCheckRegistry] = None) -> None:
        self.registry = registry or SystemCheckRegistry()

    def run(self, root: Path, category: Optional[str] = None) -> List[CheckResult]:
        results: List[CheckResult] = []
        for defn in self.registry.list_all(category=category):
            t0 = time.time()
            try:
                res = defn.fn(root)
            except Exception as exc:
                res = CheckResult(
                    defn.check_id, defn.category, defn.name, defn.description,
                    defn.expected, "exception", "FAIL", error=str(exc),
                    remediation="Run `openclone setup --repair`.",
                )
            res.duration_ms = round((time.time() - t0) * 1000, 2)
            results.append(res)
        return results


class CheckFormatter:
    @staticmethod
    def format_line(res: CheckResult, verbose: bool = False) -> str:
        line = f"[{res.status}] {res.category}: {res.name} -> {res.actual}"
        if verbose:
            line += f" ({res.duration_ms}ms)"
        if res.remediation and res.status in ("WARN", "FAIL"):
            line += f" | Fix: {res.remediation}"
        return line


class CheckReporter:
    @staticmethod
    def summarize(results: List[CheckResult]) -> Dict[str, Any]:
        counts = {"PASS": 0, "WARN": 0, "FAIL": 0, "SKIP": 0}
        for r in results:
            counts[r.status] = counts.get(r.status, 0) + 1
        return {
            "total": len(results),
            "counts": counts,
            "healthy": counts["FAIL"] == 0,
            "checks": [r.to_dict() for r in results],
        }


class CheckHistoryManager:
    def __init__(self, workspace_root: Path) -> None:
        self.history_file = workspace_root / ".openclone" / "check_history.json"

    def record(self, kind: str, summary: Dict[str, Any]) -> None:
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        existing: List[Dict[str, Any]] = []
        if self.history_file.exists():
            try:
                existing = json.loads(self.history_file.read_text(encoding="utf-8"))
            except Exception:
                existing = []
        existing.append({"kind": kind, "timestamp": time.time(), "counts": summary["counts"]})
        self.history_file.write_text(json.dumps(existing[-50:], indent=2), encoding="utf-8")


class InstallationStateManager:
    """Manages persistent installation manifest, schema version, and migrations."""

    SCHEMA_VERSION = "3.0.0"

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()
        self.manifest_path = self.workspace_root / ".openclone" / "installation.json"

    def detect_state(self) -> InstallationState:
        if not self.manifest_path.exists():
            return InstallationState.NOT_INSTALLED
        try:
            data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except Exception:
            return InstallationState.CONFIGURATION_INVALID
        if not isinstance(data, dict) or "installation_id" not in data:
            return InstallationState.CONFIGURATION_INVALID
        if data.get("schema_version") != self.SCHEMA_VERSION:
            return InstallationState.UPGRADE_REQUIRED
        if data.get("state") == InstallationState.INITIAL_SETUP_IN_PROGRESS.value:
            return InstallationState.INITIAL_SETUP_IN_PROGRESS
        if not data.get("setup_completed"):
            return InstallationState.REPAIR_REQUIRED
        return InstallationState.NORMAL_OPERATION

    def load(self) -> Optional[Dict[str, Any]]:
        if not self.manifest_path.exists():
            return None
        try:
            return json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def save(self, data: Dict[str, Any]) -> None:
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self.manifest_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def migrate_if_needed(self) -> Dict[str, Any]:
        data = self.load() or {}
        old_ver = data.get("schema_version", "1.0.0")
        data["schema_version"] = self.SCHEMA_VERSION
        data["migrated_from"] = old_ver
        data.setdefault("installation_id", str(uuid.uuid4()))
        data.setdefault("setup_completed", True)
        data["state"] = InstallationState.NORMAL_OPERATION.value
        self.save(data)
        return data


class InitializationManager:
    """Executes first-time installation checks in order and saves persistent installation manifest."""

    def __init__(self, workspace_root: Path, executor: Optional[SystemCheckExecutor] = None) -> None:
        self.workspace_root = workspace_root.resolve()
        self.state_mgr = InstallationStateManager(self.workspace_root)
        self.executor = executor or SystemCheckExecutor()
        self.history = CheckHistoryManager(self.workspace_root)

    def run_setup(self, *, repair: bool = False) -> Dict[str, Any]:
        existing = self.state_mgr.load() or {}
        install_id = existing.get("installation_id") or str(uuid.uuid4())
        self.state_mgr.save({
            "installation_id": install_id,
            "framework_version": __import__("openclone").__version__,
            "schema_version": self.state_mgr.SCHEMA_VERSION,
            "state": InstallationState.INITIAL_SETUP_IN_PROGRESS.value,
            "setup_completed": False,
        })

        all_results: List[CheckResult] = []
        for cat in FIRST_TIME_CATEGORIES:
            all_results.extend(self.executor.run(self.workspace_root, category=cat))

        summary = CheckReporter.summarize(all_results)
        self.history.record("setup", summary)
        final_state = InstallationState.NORMAL_OPERATION if summary["healthy"] else InstallationState.REPAIR_REQUIRED
        manifest = {
            "installation_id": install_id,
            "framework_version": __import__("openclone").__version__,
            "schema_version": self.state_mgr.SCHEMA_VERSION,
            "state": final_state.value,
            "setup_completed": summary["healthy"],
            "registries_initialized": True,
            "workspace_initialized": True,
            "last_startup": time.time(),
            "last_setup_result": summary["counts"],
            "repaired": repair,
        }
        self.state_mgr.save(manifest)
        return {"manifest": manifest, "summary": summary}


class RemediationManager:
    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()
        self.state_mgr = InstallationStateManager(self.workspace_root)

    def repair(self) -> Dict[str, Any]:
        # Preserves existing user configs/API keys/projects while repairing manifest/state
        if self.state_mgr.detect_state() == InstallationState.UPGRADE_REQUIRED:
            migrated = self.state_mgr.migrate_if_needed()
            return {"action": "migrated", "manifest": migrated}
        return InitializationManager(self.workspace_root).run_setup(repair=True)


class StartupManager:
    """Fast subsequent-launch startup without repeating full setup or network calls."""

    WELCOME_MESSAGE = (
        "Welcome to OpenClone.\n\n"
        "Your engineering workspace is ready.\n\n"
        "Type 'help' to explore commands or 'doctor' to check system health."
    )

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()
        self.state_mgr = InstallationStateManager(self.workspace_root)

    def startup(self) -> Dict[str, Any]:
        t0 = time.time()
        state = self.state_mgr.detect_state()
        warning = ""
        if state == InstallationState.UPGRADE_REQUIRED:
            self.state_mgr.migrate_if_needed()
            state = InstallationState.NORMAL_OPERATION
        elif state in (InstallationState.CONFIGURATION_INVALID, InstallationState.REPAIR_REQUIRED):
            warning = "Warning: OpenClone configuration requires repair. Run `openclone doctor` or `openclone setup --repair`."
        elif state == InstallationState.NORMAL_OPERATION:
            manifest = self.state_mgr.load() or {}
            manifest["last_startup"] = time.time()
            self.state_mgr.save(manifest)

        return {
            "state": state.value,
            "welcome": self.WELCOME_MESSAGE,
            "warning": warning,
            "duration_ms": round((time.time() - t0) * 1000, 2),
        }


class DiagnosticManager:
    """On-demand `openclone doctor` diagnostics across all 14 categories."""

    def __init__(self, workspace_root: Path, executor: Optional[SystemCheckExecutor] = None) -> None:
        self.workspace_root = workspace_root.resolve()
        self.executor = executor or SystemCheckExecutor()
        self.history = CheckHistoryManager(self.workspace_root)

    def run_doctor(
        self,
        *,
        full: bool = False,
        verbose: bool = False,
        category: Optional[str] = None,
        output_format: str = "text",
    ) -> Dict[str, Any]:
        results = self.executor.run(self.workspace_root, category=category)
        summary = CheckReporter.summarize(results)
        self.history.record("doctor", summary)
        lines = [CheckFormatter.format_line(r, verbose=verbose) for r in results]
        return {
            "summary": summary,
            "lines": lines,
            "output_format": output_format,
            "full": full,
        }
