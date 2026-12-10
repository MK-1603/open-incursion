"""Persistent command-driven engineering terminal for OpenClone v3.0.0."""
from __future__ import annotations

import atexit
import difflib
import json
import os
import platform
import shlex
import subprocess
import time
import traceback
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import openclone

from src.openclone.git_agent.runner import redact_git_output
from src.openclone.intelligence.integration_health import IntegrationHealthService
from src.openclone.terminal.backend import TerminalBackend
from src.openclone.terminal.command_registry import (
    CommandAliasManager,
    CommandCompletionManager,
    CommandDispatcher,
    CommandHelpManager,
    CommandHistoryManager,
    CommandPermissionManager,
    CommandRegistry,
)
from src.openclone.terminal.components import (
    BannerRenderer,
    ErrorRenderer,
    SessionInformation,
    TableRenderer,
    TerminalTheme,
    WarningRenderer,
    collect_live_status,
)
from src.openclone.terminal.terminal_manager import TerminalManager


COMMAND_CATALOG: List[str] = [
    "help",
    "version",
    "status",
    "doctor",
    "dashboard",
    "config",
    "clear",
    "history",
    "exit",
    "projects list",
    "projects inspect",
    "projects analyze",
    "projects create",
    "agents list",
    "agents inspect",
    "agents run",
    "skills list",
    "skills inspect",
    "skills validate",
    "prompt list",
    "prompt create",
    "prompt validate",
    "prompt optimize",
    "prompt execute",
    "prompt history",
    "workflows list",
    "workflows inspect",
    "workflows run",
    "engineering domains",
    "engineering inspect",
    "runtime status",
    "runtime start",
    "runtime stop",
    "git status",
    "git diff",
    "git review",
    "git validate",
    "git commit",
    "git push",
    "git pull",
    "git history",
    "test run",
    "check all",
    "security scan",
    "providers list",
    "providers test",
    "mcp list",
    "mcp inspect",
    "plugins list",
    "plugins validate",
    "logs",
    "logs errors",
    "logs inspect",
    "report",
    "ai providers",
    "ai status",
    "ai doctor",
    "ai setup",
    "ai test",
    "ai models",
    "ai default",
    "ai compare",
    "ai usage",
    "ai history",
    "open chatgpt",
    "open claude",
    "open gemini",
    "open kimi",
    "open qwen",
    "open ai",
    "ask",
    "research",
    "design",
    "connect github",
    "connect vercel",
    "connect render",
    "connections list",
    "connections status",
    "github status",
    "vercel status",
    "render status",
    "ship --dry-run",
    "ship preview",
    "database providers",
    "database status",
    "auth status",
    "auth verify",
    "storage status",
    "email status",
    "cache status",
    "jobs status",
    "infrastructure inspect",
    "infrastructure plan",
    "budget limits",
]

ALIASES: Dict[str, str] = {
    "?": "help",
    "q": "exit",
    "quit": "exit",
    "cls": "clear",
    "st": "status",
    "diag": "doctor",
    "dash": "dashboard",
}

DESTRUCTIVE_TOKENS = {"delete", "reset", "remove", "force", "push"}


class OpenCloneShell:
    """Persistent command-driven engineering terminal (no numbered menu required)."""

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        *,
        theme: Optional[TerminalTheme] = None,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
        verbose: bool = False,
        as_json: bool = False,
    ) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.theme = theme or TerminalTheme()
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.verbose = verbose
        self.as_json = as_json
        self.registry = CommandRegistry()
        self.help_mgr = CommandHelpManager(self.registry, self.theme)
        self.completion_mgr = CommandCompletionManager(self.registry)
        self.dispatcher = CommandDispatcher(self.registry)
        self.history_mgr = CommandHistoryManager(self.workspace_root / ".openclone" / "history.txt")
        self.history: List[str] = self.history_mgr.items
        self.session_vars: Dict[str, str] = {"workspace": str(self.workspace_root)}
        self.backend = TerminalBackend(self.workspace_root)
        self.health = IntegrationHealthService(self.workspace_root)
        self.terminal_mgr = TerminalManager(
            stream=self.theme.stream,
            output_fn=None if output_fn is print else output_fn,
        )
        self._active_children: List[subprocess.Popen] = []
        atexit.register(self.cleanup)
        self._bind_readline()

    def cleanup(self) -> None:
        """Terminate any tracked child processes cleanly on exit or interrupt."""
        for proc in list(self._active_children):
            try:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        self._active_children.clear()

    def autocomplete(self, prefix: str) -> List[str]:
        return self.completion_mgr.complete(prefix)

    def _bind_readline(self) -> None:
        try:
            import readline

            def _completer(text: str, state: int) -> Optional[str]:
                matches = self.autocomplete(text)
                return matches[state] if state < len(matches) else None

            readline.set_completer(_completer)
            readline.parse_and_bind("tab: complete")
            readline.parse_and_bind(r'"\C-l": clear-screen')
        except Exception:
            pass

    def clear_screen(self) -> Dict[str, Any]:
        """Clear visible screen via TerminalManager while preserving session state."""
        return self.terminal_mgr.clear_screen()

    def _record_history(self, line: str) -> None:
        self.history_mgr.add(line)
        self.history = self.history_mgr.items

    @staticmethod
    def classify_operation(tokens: List[str]) -> str:
        low = {t.lower() for t in tokens}
        if low & DESTRUCTIVE_TOKENS or any(t.startswith("--force") for t in tokens):
            return "DESTRUCTIVE"
        if low & {"run", "test", "build", "start", "stop", "execute", "scan"}:
            return "EXECUTE"
        if low & {"create", "update", "configure", "generate", "optimize", "commit"}:
            return "WRITE"
        return "READ"

    def _read_command_line(self) -> Optional[str]:
        buf: List[str] = []
        prompt = self.theme.gold("OpenClone> ")
        while True:
            try:
                line = self.input_fn(prompt if not buf else self.theme.gray("... "))
            except EOFError:
                return None
            except KeyboardInterrupt:
                buf.clear()
                self.output_fn("\n^C (type 'exit' to close)")
                continue
            if line == "\x0c":
                return "\x0c"
            if line.endswith("\\"):
                buf.append(line[:-1])
                continue
            buf.append(line)
            return " ".join(buf).strip()

    def _confirm(self, message: str) -> bool:
        try:
            ans = self.input_fn(self.theme.gold(f"{message} [y/N]: ")).strip().lower()
            return ans in ("y", "yes")
        except (EOFError, KeyboardInterrupt):
            return False

    def _run_shell_escape(self, raw_cmd: str) -> str:
        cmd_str = raw_cmd[1:].strip()
        if not cmd_str:
            return "Usage: !<shell command>"
        if not self._confirm(f"Execute OS shell command `{cmd_str}`?"):
            return "Cancelled shell execution."
        try:
            proc = subprocess.run(
                cmd_str,
                shell=True,
                cwd=str(self.workspace_root),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=30,
            )
            out = redact_git_output((proc.stdout or "") + (proc.stderr or ""))
            return f"[exit={proc.returncode}]\n{out.strip()}"
        except subprocess.TimeoutExpired:
            return "Shell command timed out after 30s."

    def _handle_natural_language(self, text: str) -> str:
        from src.openclone.intelligence.hub import IntelligenceHub

        hub = IntelligenceHub(self.workspace_root)
        plan = hub.recommend_for_domain(text)
        providers = self.health.check_providers(probe=False)
        any_configured = any(p["status"] != "NOT_CONFIGURED" for p in providers)
        diag = self.backend.diagnose_workspace() if any(w in text.lower() for w in ("inspect", "diagnose", "health", "problem", "project")) else None
        payload = {
            "mode": "intelligent-routing",
            "request": text,
            "domain_plan": plan,
            "ai_provider_available": any_configured,
            "non_ai_diagnostics": diag,
            "note": (
                "No external AI provider configured; executed local deterministic routing & workspace inspection."
                if not any_configured
                else "Routed via EngineeringIntelligenceService."
            ),
        }
        return json.dumps(payload, indent=2)

    def execute_command(self, raw_line: str) -> int:
        if raw_line == "\x0c" or raw_line.strip() == "\x0c":
            self.clear_screen()
            return 0
        line = raw_line.strip()
        if not line:
            return 0
        self._record_history(line)

        if line.startswith("!"):
            self.output_fn(self._read_or_exec_shell(line))
            return 0

        try:
            tokens = shlex.split(line)
        except ValueError as exc:
            self.output_fn(ErrorRenderer(self.theme).render(f"Parse error: {exc}"))
            return 2

        if not tokens:
            return 0

        head = ALIASES.get(tokens[0].lower(), tokens[0].lower())
        tokens = [head, *tokens[1:]]
        if tokens[0] == "openclone" and len(tokens) > 1:
            tokens = tokens[1:]

        if tokens[0] == "exit":
            self.cleanup()
            self.output_fn("Session closed.")
            return -1

        if tokens[0] == "version":
            payload = {
                "framework": "OpenClone",
                "version": openclone.__version__,
                "python": platform.python_version(),
                "os": f"{platform.system()} {platform.release()}",
                "architecture": platform.machine(),
            }
            if self.as_json or "--json" in tokens:
                self.output_fn(json.dumps(payload, indent=2))
            else:
                self.output_fn(
                    f"OpenClone v{payload['version']}\n"
                    f"Python:       {payload['python']}\n"
                    f"OS:           {payload['os']}\n"
                    f"Architecture: {payload['architecture']}"
                )
            return 0

        if tokens[0] == "status":
            from src.openclone.accounts.registry import UnifiedProviderRegistry
            from src.openclone.lifecycle_checks import InstallationStateManager
            state_mgr = InstallationStateManager(self.workspace_root)
            prov_reg = UnifiedProviderRegistry()
            payload = {
                "framework_status": state_mgr.detect_state().value,
                "workspace": str(self.workspace_root),
                "workspace_exists": self.workspace_root.is_dir(),
                "registry": {
                    "commands": len(self.registry.list_all()),
                },
                "integrations": {
                    p["provider_id"]: p["state"] for p in prov_reg.list_all()
                },
                "active_services": len(self._active_children),
            }
            if self.as_json or "--json" in tokens:
                self.output_fn(json.dumps(payload, indent=2))
            else:
                self.output_fn(
                    f"Framework Status : {payload['framework_status']}\n"
                    f"Workspace        : {payload['workspace']}\n"
                    f"Command Registry : {payload['registry']['commands']} commands\n"
                    f"Integrations     : " + ", ".join(f"{k}={v}" for k, v in payload["integrations"].items()) + "\n"
                    f"Active Services  : {payload['active_services']}"
                )
            return 0

        if tokens[0] == "help":
            if len(tokens) > 1:
                target = " ".join(tokens[1:]).lower()
                grp_help = self.help_mgr.render_group_help(target)
                if grp_help:
                    self.output_fn(grp_help)
                    return 0
                spec = self.registry.get(target)
                if spec:
                    self.output_fn(self.help_mgr.render_command_help(spec))
                    return 0
                matches = self.completion_mgr.complete(target)
                if not matches:
                    matches = self.completion_mgr.suggest(target, n=5)
                self.output_fn(
                    f"Help for '{target}':\n  " + ("\n  ".join(matches) if matches else "No matching command or group found. Type `help` for all categories.")
                )
            else:
                self.output_fn(self.help_mgr.render_root_help())
            return 0

        if "--help" in tokens or "-h" in tokens:
            clean_toks = [t for t in tokens if t not in ("--help", "-h")]
            spec, _ = self.dispatcher.match(clean_toks)
            if spec:
                self.output_fn(self.help_mgr.render_command_help(spec))
                return 0
            if clean_toks:
                grp_help = self.help_mgr.render_group_help(clean_toks[0].lower())
                if grp_help:
                    self.output_fn(grp_help)
                    return 0
            self.output_fn(self.help_mgr.render_root_help())
            return 0

        if tokens[0] == "workspace":
            if len(tokens) > 1 and tokens[1].lower() == "inspect":
                from src.openclone.cli import _inspect_workspace_summary
                info = _inspect_workspace_summary(self.workspace_root)
                if self.as_json or "--json" in tokens:
                    self.output_fn(json.dumps(info, indent=2))
                else:
                    for k, v in info.items():
                        self.output_fn(f"{k:16}: {v}")
                return 0
            if len(tokens) > 1:
                new_ws = Path(tokens[1]).resolve()
                if new_ws.is_dir():
                    self.workspace_root = new_ws
                    self.session_vars["workspace"] = str(new_ws)
                    self.backend = TerminalBackend(new_ws)
                    self.health = IntegrationHealthService(new_ws)
                    self.output_fn(f"Switched workspace to: {new_ws}")
                    return 0
                self.output_fn(ErrorRenderer(self.theme).render(f"Workspace directory not found: {new_ws}"))
                return 1
            self.output_fn(f"Active workspace: {self.workspace_root}")
            return 0

        if tokens[0] == "ask":
            if len(tokens) > 1:
                from src.openclone.cli import main as cli_main
                return cli_main(["ask", *tokens[1:]])
            try:
                req = self.input_fn(self.theme.gold("What would you like to build?\n> ")).strip()
            except (EOFError, KeyboardInterrupt):
                return 0
            if req:
                self.output_fn(self._handle_natural_language(req))
            return 0

        if tokens[0] == "git" and len(tokens) > 1 and tokens[1] == "branches":
            tokens = ["git", "branch", "list", *tokens[2:]]

        if tokens[0] == "clear":
            self.clear_screen()
            return 0

        if tokens[0] == "history":
            self.output_fn("\n".join(f"{idx + 1}. {cmd}" for idx, cmd in enumerate(self.history)))
            return 0

        if tokens[0] == "dashboard":
            rows = collect_live_status(self.workspace_root)
            prov = self.health.check_providers(probe=False)
            mcp = self.health.check_mcp_servers()
            plugins = self.health.check_plugins()
            payload = {
                "workspace": str(self.workspace_root),
                "subsystems": rows,
                "providers": prov,
                "mcp": mcp["status"],
                "plugins": plugins["status"],
            }
            self.output_fn(json.dumps(payload, indent=2))
            return 0

        if tokens[0] == "provider":
            from src.openclone.accounts.commands import handle_provider_command
            return handle_provider_command(tokens[1:], as_json=self.as_json or ("--json" in tokens))

        if tokens[0] == "providers":
            sub = tokens[1].lower() if len(tokens) > 1 else "list"
            if sub == "test":
                self.output_fn(json.dumps(self.health.check_providers(probe=True), indent=2))
                return 0
            from src.openclone.accounts.commands import handle_provider_command
            return handle_provider_command(tokens[1:], as_json=self.as_json or ("--json" in tokens))

        if tokens[0] == "mcp":
            self.output_fn(json.dumps(self.health.check_mcp_servers(), indent=2))
            return 0

        if tokens[0] == "plugins":
            self.output_fn(json.dumps(self.health.check_plugins(), indent=2))
            return 0

        if tokens[0] == "report":
            self.output_fn(
                json.dumps(
                    {
                        "workspace": str(self.workspace_root),
                        "diagnostics": self.backend.diagnose_workspace(),
                        "providers": self.health.check_providers(probe=False),
                        "mcp": self.health.check_mcp_servers(),
                        "plugins": self.health.check_plugins(),
                    },
                    indent=2,
                )
            )
            return 0

        # Map plural/alias domain commands to existing CLI dispatcher
        cli_map = {
            "projects": "project",
            "workflows": "workflow",
            "engineering": "engineer",
            "runtime": "dev",
        }
        mapped = [cli_map.get(tokens[0], tokens[0]), *tokens[1:]]

        if tokens[0] == "agents":
            if len(tokens) > 1 and tokens[1] == "run":
                mapped = ["agent", "execute", *tokens[2:]]
            elif len(tokens) > 1 and tokens[1] == "inspect":
                from src.openclone.intelligence.agent_registry import AgentRegistry
                aid = tokens[2] if len(tokens) > 2 else "git-agent"
                desc = AgentRegistry().get(aid)
                self.output_fn(json.dumps(desc.__dict__, default=str, indent=2) if desc else f"Agent '{aid}' not found.")
                return 0 if desc else 1
            else:
                mapped = ["agents", *(t for t in tokens[1:] if t != "list")]
        elif tokens[0] == "skills":
            if len(tokens) > 1 and tokens[1] == "inspect":
                sname = tokens[2] if len(tokens) > 2 else ""
                sfile = self.workspace_root / "skills" / sname / "SKILL.md"
                self.output_fn(sfile.read_text(encoding="utf-8")[:600] if sfile.exists() else f"Skill '{sname}' not found.")
                return 0 if sfile.exists() else 1
            elif len(tokens) > 1 and tokens[1] == "validate":
                sdir = self.workspace_root / "skills"
                found = sorted(p.parent.name for p in sdir.glob("*/SKILL.md")) if sdir.is_dir() else []
                self.output_fn(json.dumps({"valid_skills": len(found), "skills": found}, indent=2))
                return 0
            else:
                mapped = ["skills", *(t for t in tokens[1:] if t != "list")]
        elif tokens[0] == "engineering":
            if len(tokens) > 1 and tokens[1] == "domains":
                from src.openclone.engineering.service import EngineeringIntelligenceService
                self.output_fn(json.dumps(EngineeringIntelligenceService(self.workspace_root).discover_departments(), indent=2))
                return 0
            mapped = ["intel", "--assess"]
        elif tokens[0] == "test" and len(tokens) > 1 and tokens[1] == "run":
            mapped = ["test", "--ci"]
        elif tokens[0] == "check":
            mapped = ["diagnose", "--json"]
        elif tokens[0] == "security" and len(tokens) > 1 and tokens[1] == "scan":
            proc = subprocess.run(
                ["python", "tools/scan_secrets.py", "--mode", "tracked"],
                cwd=str(self.workspace_root),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.output_fn((proc.stdout or "") + (proc.stderr or ""))
            return proc.returncode

        op_class = self.classify_operation(tokens)
        if op_class == "DESTRUCTIVE" and not self._confirm(f"Confirm DESTRUCTIVE operation `{' '.join(tokens)}`"):
            self.output_fn("Cancelled destructive operation.")
            return 0

        known_roots = {c.split()[0] for c in COMMAND_CATALOG} | {"project", "workflow", "engineer", "dev", "agent", "diagnose", "registry", "intel", "capabilities", "init", "ai", "open", "ask", "research", "design", "connect", "connections", "github", "browser", "apps", "chatgpt", "claude", "openai", "provider", "vercel", "render", "deploy", "ship", "database", "auth", "storage", "email", "cache", "jobs", "infrastructure", "budget"}
        if tokens[0] not in known_roots:
            # Multi-word natural language -> Intelligent Mode
            if len(tokens) >= 3:
                self.output_fn(self._handle_natural_language(line))
                return 0
            matches = difflib.get_close_matches(tokens[0], sorted(known_roots), n=3)
            if matches:
                corrected = " ".join([matches[0], *tokens[1:]])
                self.output_fn(ErrorRenderer(self.theme).render(f"Unknown command: '{tokens[0]}'", f"Did you mean: {corrected}?"))
                if self._confirm(f"Run `{corrected}`?"):
                    return self.execute_command(corrected)
                return 2
            self.output_fn(ErrorRenderer(self.theme).render(f"Unknown command: '{tokens[0]}'", "Type 'help' for commands."))
            return 2

        from src.openclone.cli import main as cli_main

        t0 = time.time()
        rc = cli_main(mapped)
        if self.verbose:
            self.output_fn(self.theme.gray(f"[completed rc={rc} in {round((time.time() - t0) * 1000, 1)}ms]"))
        return rc

    def _read_or_exec_shell(self, line: str) -> str:
        return self._run_shell_escape(line)

    def run(self, max_turns: Optional[int] = None) -> int:
        turns = 0
        try:
            while max_turns is None or turns < max_turns:
                turns += 1
                line = self._read_command_line()
                if line is None:
                    self.cleanup()
                    self.output_fn("\nSession closed.")
                    return 0
                try:
                    rc = self.execute_command(line)
                except KeyboardInterrupt:
                    self.cleanup()
                    self.output_fn("\n^C — command interrupted.")
                    continue
                except Exception as exc:
                    self.output_fn(
                        ErrorRenderer(self.theme).render(
                            f"Command failed ({type(exc).__name__}): {exc}",
                            "Run with --verbose or `doctor` for diagnostics.",
                        )
                    )
                    if self.verbose:
                        self.output_fn(traceback.format_exc())
                    continue
                if rc == -1:
                    return 0
        finally:
            self.cleanup()
        return 0
