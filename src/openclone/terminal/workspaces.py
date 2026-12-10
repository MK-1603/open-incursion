"""Centralized Navigation Engine and 13 Functional Interactive Workspaces for OpenClone CLI."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from src.openclone.terminal.backend import TerminalBackend
from src.openclone.terminal.components import (
    ErrorRenderer,
    SuccessRenderer,
    TableRenderer,
    TerminalTheme,
    WarningRenderer,
    collect_live_status,
)


@dataclass
class WorkspaceAction:
    key: str
    label: str
    description: str = ""
    handler: Optional[Callable[[], str]] = None
    submenu_id: Optional[str] = None


@dataclass
class WorkspaceScreen:
    screen_id: str
    title: str
    summary_fn: Optional[Callable[[], str]] = None
    actions: List[WorkspaceAction] = field(default_factory=list)


class NavigationEngine:
    """Stack-based terminal workspace router with breadcrumbs, search, refresh, and error recovery."""

    def __init__(
        self,
        screens: Dict[str, WorkspaceScreen],
        root_id: str = "main",
        theme: Optional[TerminalTheme] = None,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.screens = screens
        self.root_id = root_id
        self.theme = theme or TerminalTheme()
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.stack: List[str] = [root_id]
        self.history: List[str] = []

    def breadcrumb(self) -> str:
        titles = [self.screens[sid].title for sid in self.stack if sid in self.screens]
        return " / ".join(titles)

    def render_screen(self, screen: WorkspaceScreen) -> str:
        lines = [
            "",
            self.theme.gold(self.breadcrumb()),
            self.theme.gray("-" * max(40, len(self.breadcrumb()))),
        ]
        if screen.summary_fn:
            try:
                summary = screen.summary_fn()
                if summary:
                    lines.append(summary)
                    lines.append("")
            except Exception as exc:
                lines.append(ErrorRenderer(self.theme).render(f"Failed to load data: {exc}"))
                lines.append("")

        for act in screen.actions:
            lines.append(f"  {self.theme.gold(act.key.rjust(2))}. {act.label}")

        numeric_keys = [int(a.key) for a in screen.actions if a.key.isdigit() and int(a.key) > 0]
        range_label = f"1-{max(numeric_keys)}" if numeric_keys else "options"
        nav_hint = (
            f"Select {range_label} | /=search | r=refresh | b=back | m=main | h=help | q=quit"
            if len(self.stack) > 1
            else f"Select {range_label} | /=search | r=refresh | h=help | 0/q=quit"
        )
        lines.append("")
        lines.append(self.theme.gray(nav_hint))
        return "\n".join(lines)

    def run(self, max_turns: Optional[int] = None) -> int:
        turns = 0
        while max_turns is None or turns < max_turns:
            turns += 1
            current_id = self.stack[-1]
            screen = self.screens[current_id]
            self.output_fn(self.render_screen(screen))
            try:
                raw = self.input_fn(self.theme.gold("openclone> ")).strip()
            except (EOFError, KeyboardInterrupt):
                self.output_fn("\nExiting OpenClone terminal.")
                return 0

            if not raw:
                continue
            self.history.append(raw)
            low = raw.lower()

            if low in ("q", "quit", "exit") or (low == "0" and len(self.stack) == 1):
                self.output_fn(SuccessRenderer(self.theme).render("Session closed."))
                return 0

            if low in ("b", "back") or (low == "0" and len(self.stack) > 1):
                if len(self.stack) > 1:
                    self.stack.pop()
                else:
                    self.output_fn(WarningRenderer(self.theme).render("Already at main workspace."))
                continue

            if low in ("m", "main"):
                self.stack = [self.root_id]
                continue

            if low in ("r", "refresh"):
                continue

            if low in ("c", "clear"):
                self.output_fn("\033[2J\033[H" if self.theme.use_color else "\n\n")
                continue

            if low in ("h", "help", "?"):
                self.output_fn(
                    "Navigation: Enter number to open workspace or run action, "
                    "'b' to go back, 'm' for main menu, '/<term>' to search, 'r' to refresh, 'q' to quit."
                )
                continue

            if low.startswith("/"):
                q = low[1:].strip()
                matches = [
                    a for a in screen.actions if q in a.label.lower() or q == a.key.lower()
                ]
                if not matches:
                    self.output_fn(WarningRenderer(self.theme).render(f"No items matching '{q}'."))
                else:
                    for m in matches:
                        self.output_fn(f"  {self.theme.gold(m.key.rjust(2))}. {m.label}")
                continue

            action = next((a for a in screen.actions if a.key.lower() == low), None)
            if not action:
                self.output_fn(
                    ErrorRenderer(self.theme).render(
                        f"Invalid selection: '{raw}'",
                        "Choose a listed option, 'b' (back), 'm' (main), or 'q' (quit).",
                    )
                )
                continue

            if action.submenu_id:
                if action.submenu_id in self.screens:
                    self.stack.append(action.submenu_id)
                else:
                    self.output_fn(ErrorRenderer(self.theme).render("NOT IMPLEMENTED: Target workspace missing."))
                continue

            if action.handler:
                try:
                    result = action.handler()
                    self.output_fn(result)
                except Exception as exc:
                    self.output_fn(ErrorRenderer(self.theme).render(f"Operation failed: {exc}"))
            else:
                self.output_fn(WarningRenderer(self.theme).render("NOT IMPLEMENTED"))
        return 0


def build_workspace_screens(
    root: Path,
    theme: Optional[TerminalTheme] = None,
    input_fn: Callable[[str], str] = input,
) -> Dict[str, WorkspaceScreen]:
    """Build all 13 functional interactive workspaces wired to live OpenClone backends."""
    root = root.resolve()
    theme = theme or TerminalTheme()
    backend = TerminalBackend(root)

    from src.openclone.intelligence.prompt_engine import (
        PromptBuilder,
        PromptExecutionEngine,
        PromptOptimizer,
        PromptRegistry,
    )

    prompt_reg = PromptRegistry()
    prompt_exec = PromptExecutionEngine(registry=prompt_reg)

    def _safe_ei():
        from src.openclone.engineering.service import EngineeringIntelligenceService
        return EngineeringIntelligenceService(workspace_root=root)

    def _prompt_arg(prompt_text: str, default: str = "") -> str:
        val = input_fn(prompt_text).strip()
        return val if val else default

    # 1. Dashboard
    def dash_overview() -> str:
        rows = collect_live_status(root)
        stack = backend.detect_stack()
        dev = backend.dev_status()
        logs_info = backend.collect_logs(lines=10)
        from src.openclone.git_agent import GitAgent
        git_ov = GitAgent(root).repository.inspect()
        lines = [
            f"Workspace: {root}",
            f"Languages: {', '.join(stack['languages']) or 'Generic'}",
            f"Git: {git_ov.branch or 'N/A'} ({git_ov.working_tree_state}, staged={len(git_ov.staged_files)}, unstaged={len(git_ov.unstaged_files)}, untracked={len(git_ov.untracked_files)})",
            f"Tracked Services: {dev['running_count']} running / {dev['process_count']} total | Log files: {len(logs_info['log_files'])}",
            TableRenderer(theme).render(
                ["Subsystem", "Status", "Detail"],
                [[r["component"], r["status"], r["detail"]] for r in rows],
            ),
        ]
        return "\n".join(lines)

    # 2. Projects
    projects_reg_file = root / ".openclone" / "projects.json"

    def _load_registered_projects() -> List[Dict[str, str]]:
        if projects_reg_file.exists():
            try:
                data = json.loads(projects_reg_file.read_text(encoding="utf-8"))
                if isinstance(data, list):
                    return data
            except Exception:
                pass
        return [{"name": root.name, "path": str(root)}]

    def _save_registered_projects(items: List[Dict[str, str]]) -> None:
        projects_reg_file.parent.mkdir(parents=True, exist_ok=True)
        projects_reg_file.write_text(json.dumps(items, indent=2), encoding="utf-8")

    # 3. Prompt Engineering handlers
    def prompt_list_action() -> str:
        rows = [
            [t.prompt_id, t.domain, t.task_category, t.version, t.name]
            for t in prompt_reg.list_all()
        ]
        return TableRenderer(theme).render(["ID", "Domain", "Category", "Version", "Name"], rows)

    def prompt_categories_action() -> str:
        cats = prompt_reg.list_categories()
        return TableRenderer(theme).render(["Category", "Description"], [[c["name"], c["description"]] for c in cats])

    def prompt_create_action() -> str:
        pid = _prompt_arg("Prompt ID (e.g. api-task-1): ", f"prompt-{int(time.time())}")
        name = _prompt_arg("Name: ", "Custom Engineering Prompt")
        objective = _prompt_arg("Objective: ", "Implement and test feature cleanly")
        category = _prompt_arg("Category (e.g. architecture, backend-engineering): ", "architecture")
        res = PromptBuilder(registry=prompt_reg, workspace_root=root).build(
            objective=objective,
            task_category=category,
            prompt_id=pid,
            name=name,
            register=True,
        )
        return f"Created prompt '{res['template'].prompt_id}' (agents={res['routed_intelligence']['agents']})"

    def prompt_validate_action() -> str:
        pid = _prompt_arg("Prompt ID to validate [prompt-engineering-task]: ", "prompt-engineering-task")
        tpl = prompt_reg.get(pid)
        if not tpl:
            return f"Prompt '{pid}' not found."
        return json.dumps(prompt_reg.validate_schema(tpl), indent=2)

    def prompt_optimize_action() -> str:
        target = _prompt_arg("Prompt ID or text [prompt-engineering-task]: ", "prompt-engineering-task")
        tpl = prompt_reg.get(target)
        text = tpl.template if tpl else target
        return json.dumps(PromptOptimizer().analyze(text), indent=2)

    def prompt_execute_action() -> str:
        target = _prompt_arg("Prompt ID or text [prompt-engineering-task]: ", "prompt-engineering-task")
        tpl = prompt_reg.get(target)
        vars_map: Dict[str, str] = {}
        if tpl and tpl.required_variables:
            for v in tpl.required_variables:
                vars_map[v] = _prompt_arg(f"Variable '{v}': ", f"sample-{v}")
        res = prompt_exec.execute(target, variables=vars_map)
        return json.dumps(res, indent=2)

    # 4. Engineering Workspace handlers
    def eng_domains_action() -> str:
        depts = _safe_ei().discover_departments()
        return TableRenderer(theme).render(
            ["ID", "Name", "Focus"],
            [[d.get("id", ""), d.get("name", ""), d.get("description", "")[:50]] for d in depts],
        )

    def eng_route_action() -> str:
        req = _prompt_arg("Describe engineering task: ", "Build FastAPI backend with tests")
        return json.dumps(_safe_ei().classify_and_route(req), indent=2)

    # 5. AI Agents handlers
    def agent_list_action() -> str:
        agents = _safe_ei().discover_agents()
        return TableRenderer(theme).render(
            ["ID", "Name", "Department", "Tier"],
            [[a["id"], a["name"], a["department"], a["tier"]] for a in agents[:25]],
        )

    def agent_search_action() -> str:
        q = _prompt_arg("Search agent keyword: ", "backend").lower()
        agents = [a for a in _safe_ei().discover_agents() if q in (a["id"] + a["name"] + a["department"]).lower()]
        if not agents:
            return f"No agents matching '{q}'."
        return TableRenderer(theme).render(["ID", "Name", "Department"], [[a["id"], a["name"], a["department"]] for a in agents[:25]])

    def agent_execute_action() -> str:
        has_provider = any(bool(os.environ.get(k)) for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "OLLAMA_HOST"))
        task = _prompt_arg("Task for agent routing: ", "Audit backend API routes")
        routed = _safe_ei().classify_and_route(task)
        if not has_provider:
            return (
                "CONFIGURATION REQUIRED: No external LLM provider key (OPENAI_API_KEY / ANTHROPIC_API_KEY / GEMINI_API_KEY / OLLAMA_HOST) configured.\n"
                f"Deterministic Routing Plan:\n{json.dumps(routed, indent=2)}"
            )
        exec_res = prompt_exec.execute(task)
        return json.dumps({"routed": routed, "execution": exec_res}, indent=2)

    # 6. Skills handlers
    def skill_list_action() -> str:
        skills = _safe_ei().discover_skills()
        return TableRenderer(theme).render(
            ["ID", "Name", "Category"],
            [[s.get("id", ""), s.get("name", ""), s.get("category", "")] for s in skills[:30]],
        )

    def skill_disk_action() -> str:
        sdir = root / "skills"
        found = sorted(p.parent.name for p in sdir.glob("*/SKILL.md")) if sdir.is_dir() else []
        return f"Discovered {len(found)} workspace SKILL.md modules:\n" + ", ".join(found)

    # 7. Workflows handlers
    def wf_list_action() -> str:
        from src.openclone.engineering.mk_framework import MKFrameworkBridge
        wfs = MKFrameworkBridge(root).list_workflows()
        return "\n".join(wfs) if wfs else "No workflows found."

    def wf_run_action() -> str:
        req = _prompt_arg("Workflow requirement: ", "Design modular API")
        return json.dumps(_safe_ei().classify_and_route(req), indent=2)

    # 8. Development Runtime handlers
    def rt_start_action() -> str:
        name = _prompt_arg("Service name [dev-server]: ", "dev-server")
        return json.dumps(backend.dev_start(name=name), indent=2)

    def rt_stop_action() -> str:
        name = _prompt_arg("Service name (leave blank for all): ", "")
        return json.dumps(backend.dev_stop(name=name or None), indent=2)

    def rt_status_action() -> str:
        return json.dumps(backend.dev_status(), indent=2)

    # 9. Logs handlers
    def logs_view_action(level: Optional[str] = None) -> str:
        collected = backend.collect_logs(lines=50)
        if level:
            for entry in collected["entries"]:
                entry["tail"] = [l for l in entry["tail"] if level.upper() in l.upper()]
        return json.dumps(collected, indent=2)

    # 10. Diagnostics handlers
    def diag_system_action() -> str:
        return json.dumps(backend.diagnose_workspace(), indent=2)

    def diag_error_classify_action() -> str:
        msg = _prompt_arg("Paste error message to classify: ", "ModuleNotFoundError: No module named openclone")
        return json.dumps(backend.classify_error(msg), indent=2)

    # 11. Testing & Quality handlers
    def test_discover_action() -> str:
        tests_dir = root / "tests"
        files = sorted(p.name for p in tests_dir.glob("test_*.py")) if tests_dir.is_dir() else []
        return f"Discovered {len(files)} test modules:\n" + "\n".join(files[:30])

    def test_run_targeted_action() -> str:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/test_premium_terminal.py", "tests/test_prompt_engineering_v3.py", "-q"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=120,
        )
        return (proc.stdout or "") + (proc.stderr or "")

    def test_repo_validate_action() -> str:
        proc = subprocess.run(
            [sys.executable, "tools/validate_repository.py"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=120,
        )
        return (proc.stdout or "") + (proc.stderr or "")

    def test_secret_scan_action() -> str:
        proc = subprocess.run(
            [sys.executable, "tools/scan_secrets.py", "--mode", "tracked"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=120,
        )
        return (proc.stdout or "") + (proc.stderr or "")

    # 12. MCP & Integrations handlers
    def mcp_list_action() -> str:
        mcp_path = root / ".mcp.json"
        if not mcp_path.exists():
            return "CONFIGURATION REQUIRED: No .mcp.json in workspace."
        data = json.loads(mcp_path.read_text(encoding="utf-8"))
        return json.dumps({"mcpServers": list((data.get("mcpServers") or {}).keys())}, indent=2)

    def provider_status_action() -> str:
        providers = [
            ("OPENAI_API_KEY", "OpenAI", "$env:OPENAI_API_KEY=\"<your-key>\""),
            ("ANTHROPIC_API_KEY", "Anthropic", "$env:ANTHROPIC_API_KEY=\"<your-key>\""),
            ("GEMINI_API_KEY", "Google Gemini", "$env:GEMINI_API_KEY=\"<your-key>\""),
            ("OLLAMA_HOST", "Ollama (Local)", "$env:OLLAMA_HOST=\"http://127.0.0.1:11434\""),
        ]
        rows = [
            [env_var, "CONFIGURED" if os.environ.get(env_var) else "NOT CONFIGURED"]
            for env_var, _label, _cmd in providers
        ]
        out = [TableRenderer(theme).render(["Provider Env", "Status"], rows)]
        missing = [(env_var, label, cmd) for env_var, label, cmd in providers if not os.environ.get(env_var)]
        if missing:
            out.append("")
            out.append("How to configure missing providers (PowerShell / Bash):")
            for env_var, label, ps_cmd in missing:
                out.append(f"  - {label} ({env_var}):")
                out.append(f"      PowerShell (current session): {ps_cmd}")
                if env_var == "OLLAMA_HOST":
                    out.append("      PowerShell (persistent):      setx OLLAMA_HOST \"http://127.0.0.1:11434\"")
                    out.append("      Linux/macOS:                  export OLLAMA_HOST=\"http://127.0.0.1:11434\"")
                else:
                    out.append(f"      PowerShell (persistent):      setx {env_var} \"<your-key>\"")
                    out.append(f"      Linux/macOS:                  export {env_var}=\"<your-key>\"")
            out.append("  Tip: Never commit real API keys; keep secrets in environment variables or gitignored .env files.")
        return "\n".join(out)

    def plugin_info_action() -> str:
        manifests = [p for p in ("plugin.json", ".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".agent-plugin/plugin.json") if (root / p).exists()]
        return "Detected manifests:\n" + "\n".join(manifests) if manifests else "No plugin manifests found."

    # 13. Settings handlers
    settings_file = root / ".openclone" / "settings.json"

    def settings_view_action() -> str:
        if settings_file.exists():
            return settings_file.read_text(encoding="utf-8")
        return json.dumps({"theme": "dark", "banner": True, "workspace": str(root)}, indent=2)

    def settings_reset_action() -> str:
        confirm = _prompt_arg("Reset workspace settings? Type 'YES' to confirm: ", "no")
        if confirm != "YES":
            return "Cancelled: existing settings preserved."
        settings_file.parent.mkdir(parents=True, exist_ok=True)
        payload = {"theme": "dark", "banner": True, "workspace": str(root)}
        settings_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return "Settings reset to defaults."

    screens: Dict[str, WorkspaceScreen] = {
        "main": WorkspaceScreen(
            screen_id="main",
            title="OPENCLONE",
            actions=[
                WorkspaceAction("1", "Dashboard", submenu_id="dashboard"),
                WorkspaceAction("2", "Projects", submenu_id="projects"),
                WorkspaceAction("3", "Prompt Engineering", submenu_id="prompt"),
                WorkspaceAction("4", "Engineering Workspace", submenu_id="engineering"),
                WorkspaceAction("5", "AI Agents", submenu_id="agents"),
                WorkspaceAction("6", "Skills", submenu_id="skills"),
                WorkspaceAction("7", "Workflows", submenu_id="workflows"),
                WorkspaceAction("8", "Development Runtime", submenu_id="runtime"),
                WorkspaceAction("9", "Logs & Monitoring", submenu_id="logs"),
                WorkspaceAction("10", "Diagnostics", submenu_id="diagnostics"),
                WorkspaceAction("11", "Testing & Quality", submenu_id="testing"),
                WorkspaceAction("12", "MCP & Integrations", submenu_id="integrations"),
                WorkspaceAction("13", "Settings", submenu_id="settings"),
                WorkspaceAction("14", "Git Agent", submenu_id="git_agent"),
                WorkspaceAction("0", "Exit"),
            ],
        ),
        "dashboard": WorkspaceScreen(
            screen_id="dashboard",
            title="DASHBOARD",
            summary_fn=dash_overview,
            actions=[
                WorkspaceAction("1", "Refresh System Overview", handler=dash_overview),
                WorkspaceAction("2", "Open Diagnostics", submenu_id="diagnostics"),
                WorkspaceAction("3", "Open Runtime Status", handler=rt_status_action),
                WorkspaceAction("4", "Integration Health", handler=provider_status_action),
            ],
        ),
        "projects": WorkspaceScreen(
            screen_id="projects",
            title="PROJECTS",
            actions=[
                WorkspaceAction("1", "List Registered Projects", handler=lambda: json.dumps(_load_registered_projects(), indent=2)),
                WorkspaceAction("2", "Inspect Current Project Stack", handler=lambda: json.dumps(backend.detect_stack(), indent=2)),
                WorkspaceAction("3", "Register Current Workspace", handler=lambda: (_save_registered_projects(_load_registered_projects() + [{"name": root.name, "path": str(root)}]), "Registered workspace.")[1]),
                WorkspaceAction("4", "Create Governed Project", handler=lambda: "Use `openclone project create --name <name>` for scaffold initialization."),
            ],
        ),
        "prompt": WorkspaceScreen(
            screen_id="prompt",
            title="PROMPT ENGINEERING",
            actions=[
                WorkspaceAction("1", "Templates (List)", handler=prompt_list_action),
                WorkspaceAction("2", "Categories", handler=prompt_categories_action),
                WorkspaceAction("3", "Prompt Builder (Create)", handler=prompt_create_action),
                WorkspaceAction("4", "Validation", handler=prompt_validate_action),
                WorkspaceAction("5", "Optimization", handler=prompt_optimize_action),
                WorkspaceAction("6", "Execute Prompt", handler=prompt_execute_action),
                WorkspaceAction("7", "Execution & Registry History", handler=lambda: json.dumps({"registry_history": prompt_reg.get_history(), "executions": prompt_exec.get_executions()}, indent=2)),
            ],
        ),
        "engineering": WorkspaceScreen(
            screen_id="engineering",
            title="ENGINEERING WORKSPACE",
            actions=[
                WorkspaceAction("1", "Domain Explorer", handler=eng_domains_action),
                WorkspaceAction("2", "Route Engineering Task", handler=eng_route_action),
                WorkspaceAction("3", "Discover Engineering Roles", handler=lambda: json.dumps(_safe_ei().discover_roles()[:15], indent=2)),
            ],
        ),
        "agents": WorkspaceScreen(
            screen_id="agents",
            title="AI AGENTS",
            actions=[
                WorkspaceAction("1", "Agent Registry", handler=agent_list_action),
                WorkspaceAction("2", "Search Agents", handler=agent_search_action),
                WorkspaceAction("3", "Execute Agent Task", handler=agent_execute_action),
                WorkspaceAction("4", "Provider Status", handler=provider_status_action),
            ],
        ),
        "skills": WorkspaceScreen(
            screen_id="skills",
            title="SKILLS",
            actions=[
                WorkspaceAction("1", "Skill Registry", handler=skill_list_action),
                WorkspaceAction("2", "Discover Workspace SKILL.md", handler=skill_disk_action),
            ],
        ),
        "workflows": WorkspaceScreen(
            screen_id="workflows",
            title="WORKFLOWS",
            actions=[
                WorkspaceAction("1", "Workflow Registry", handler=wf_list_action),
                WorkspaceAction("2", "Execute Workflow Routing", handler=wf_run_action),
            ],
        ),
        "runtime": WorkspaceScreen(
            screen_id="runtime",
            title="DEVELOPMENT RUNTIME",
            actions=[
                WorkspaceAction("1", "Service Status", handler=rt_status_action),
                WorkspaceAction("2", "Start Service", handler=rt_start_action),
                WorkspaceAction("3", "Stop Service", handler=rt_stop_action),
                WorkspaceAction("4", "Runtime Logs", handler=lambda: logs_view_action(None)),
            ],
        ),
        "logs": WorkspaceScreen(
            screen_id="logs",
            title="LOGS & MONITORING",
            actions=[
                WorkspaceAction("1", "View Recent Logs", handler=lambda: logs_view_action(None)),
                WorkspaceAction("2", "Filter Error Logs", handler=lambda: logs_view_action("ERROR")),
            ],
        ),
        "diagnostics": WorkspaceScreen(
            screen_id="diagnostics",
            title="DIAGNOSTICS",
            actions=[
                WorkspaceAction("1", "System & Workspace Diagnostics", handler=diag_system_action),
                WorkspaceAction("2", "Classify Error Message", handler=diag_error_classify_action),
                WorkspaceAction("3", "Security Secret Scan", handler=test_secret_scan_action),
            ],
        ),
        "testing": WorkspaceScreen(
            screen_id="testing",
            title="TESTING & QUALITY",
            actions=[
                WorkspaceAction("1", "Discover Tests", handler=test_discover_action),
                WorkspaceAction("2", "Run Terminal & Prompt Tests", handler=test_run_targeted_action),
                WorkspaceAction("3", "Run Repository Validator", handler=test_repo_validate_action),
                WorkspaceAction("4", "Run Secret Scanner", handler=test_secret_scan_action),
            ],
        ),
        "integrations": WorkspaceScreen(
            screen_id="integrations",
            title="MCP & INTEGRATIONS",
            actions=[
                WorkspaceAction("1", "MCP Server Registry", handler=mcp_list_action),
                WorkspaceAction("2", "Provider Status", handler=provider_status_action),
                WorkspaceAction("3", "Plugin Manifests", handler=plugin_info_action),
            ],
        ),
        "settings": WorkspaceScreen(
            screen_id="settings",
            title="SETTINGS",
            actions=[
                WorkspaceAction("1", "View Current Settings", handler=settings_view_action),
                WorkspaceAction("2", "Reset Settings (Requires Confirmation)", handler=settings_reset_action),
            ],
        ),
        "git_agent": WorkspaceScreen(
            screen_id="git_agent",
            title="GIT AGENT",
            summary_fn=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).repository.inspect().to_dict(), indent=2),
            actions=[
                WorkspaceAction("1", "Repository Overview & Working Tree", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).status_overview(), indent=2)),
                WorkspaceAction("2", "Inspect Changes & Diff", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).changes.analyze(), indent=2)),
                WorkspaceAction("3", "Manage Branches (List)", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).branches.list_branches(), indent=2)),
                WorkspaceAction("4", "Review Code", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).reviewer.review(), indent=2)),
                WorkspaceAction("5", "Run Pre-Commit Validation", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).validator.validate(), indent=2)),
                WorkspaceAction("6", "Suggest Commit Message", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).commits.suggest_message(), indent=2)),
                WorkspaceAction("7", "Resolve Conflicts", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).conflicts.inspect_conflicts(), indent=2)),
                WorkspaceAction("8", "View Git History", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).commits.history(), indent=2)),
                WorkspaceAction("9", "Release Engineering", handler=lambda: json.dumps(__import__("src.openclone.git_agent", fromlist=["GitAgent"]).GitAgent(root).release.inspect_release(), indent=2)),
            ],
        ),
    }
    return screens
