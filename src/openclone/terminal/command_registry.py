"""Centralized Command Architecture: Registry, Groups, Parser, Validator, Help, Permissions & Formatting."""
from __future__ import annotations

import difflib
import shlex
import shutil
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.openclone.terminal.components import TerminalTheme


COMMAND_GROUPS: Tuple[Tuple[str, str, str], ...] = (
    ("01. CORE", "core", "Session, help, diagnostics, configuration, and workspace controls"),
    ("02. WORKSPACE", "workspace", "Project discovery, inspection, creation, and analysis"),
    ("03. ENGINEERING", "engineering", "Engineering domains, specialists, and capabilities"),
    ("04. AI & INTELLIGENCE", "ai", "AI providers, model routing, prompts, agents, skills, and research"),
    ("05. DESIGN", "design", "Design systems, tokens, accessibility, and visual QA"),
    ("06. DATA & DATABASE", "database", "Database providers, schemas, migrations, backups, and health"),
    ("07. SECURITY & QUALITY", "security", "Authentication, RBAC, tests, secret scanning, and quality checks"),
    ("08. INTEGRATIONS", "integrations", "MCP servers, plugins, and external account connections"),
    ("09. INFRASTRUCTURE", "infrastructure", "Storage, email, cache, background jobs, free-tier, and budgets"),
    ("10. VERSION CONTROL", "git", "Git status, diffs, code review, commits, branches, and GitHub"),
    ("11. DEPLOYMENT", "deployment", "Vercel, Render, unified deployment control plane, and ship"),
    ("12. AUTOMATION", "automation", "Engineering workflows and feedback loops"),
    ("13. DISTRIBUTION", "distribution", "Windows executable, installer, and release packaging"),
    ("14. DOCUMENTATION", "documentation", "Logs, reports, and documentation generation"),
)


@dataclass
class CommandSpec:
    command_id: str
    group: str
    description: str
    required_args: List[str] = field(default_factory=list)
    optional_args: List[str] = field(default_factory=list)
    examples: List[str] = field(default_factory=list)
    permission: str = "READ"  # READ | WRITE | EXECUTE | DESTRUCTIVE
    handler: Optional[Callable[[List[str]], int]] = None


class CommandGroupRegistry:
    def __init__(self) -> None:
        self._groups: Dict[str, Dict[str, str]] = {
            slug: {"label": label, "slug": slug, "description": desc}
            for label, slug, desc in COMMAND_GROUPS
        }

    def get(self, slug: str) -> Optional[Dict[str, str]]:
        return self._groups.get(slug.lower())

    def list_all(self) -> List[Dict[str, str]]:
        return list(self._groups.values())


class CommandRegistry:
    """Single source of truth for all OpenClone commands with duplicate detection."""

    def __init__(self) -> None:
        self.groups = CommandGroupRegistry()
        self._commands: Dict[str, CommandSpec] = {}
        self._seed_canonical_commands()

    def register(self, spec: CommandSpec) -> None:
        cid = spec.command_id.strip().lower()
        if cid in self._commands:
            raise ValueError(f"Duplicate command registration blocked: '{cid}'")
        if not self.groups.get(spec.group):
            raise ValueError(f"Unknown command group '{spec.group}' for '{cid}'")
        spec.command_id = cid
        self._commands[cid] = spec

    def get(self, command_id: str) -> Optional[CommandSpec]:
        return self._commands.get(command_id.strip().lower())

    def list_all(self, group: Optional[str] = None) -> List[CommandSpec]:
        cmds = list(self._commands.values())
        if group:
            g = group.strip().lower()
            cmds = [c for c in cmds if c.group == g]
        return cmds

    def all_ids(self) -> List[str]:
        return list(self._commands.keys())

    def _seed_canonical_commands(self) -> None:
        seeds = [
            # 01. CORE
            CommandSpec("help", "core", "Show organized command groups or detailed command help", optional_args=["[group|command]"], examples=["help", "help database", "database migrate --help"]),
            CommandSpec("version", "core", "Display OpenClone version"),
            CommandSpec("status", "core", "Inspect live framework, registry, and runtime status"),
            CommandSpec("setup", "core", "Run first-time setup or repair OpenClone installation", optional_args=["[--repair]"], permission="WRITE"),
            CommandSpec("doctor", "core", "Diagnose Python, dependencies, workspace, and integrations", optional_args=["[--full] [--verbose] [--fix] [--category <cat>] [--output json]"]),
            CommandSpec("install status", "core", "Show active OpenClone installation, resources, and paths"),
            CommandSpec("install verify", "core", "Verify installation integrity, worker contracts, and templates"),
            CommandSpec("install repair", "core", "Repair user data layout and validate bundled resources"),
            CommandSpec("install update", "core", "Check or apply OpenClone updates while preserving user data"),
            CommandSpec("install uninstall", "core", "Show safe uninstallation guidance preserving user data"),
            CommandSpec("dashboard", "core", "Show consolidated live engineering dashboard"),
            CommandSpec("config", "core", "Inspect or validate configuration", optional_args=["[show|validate|path|inspect]"]),
            CommandSpec("uninstall", "core", "Uninstall OpenClone binaries while preserving user data", optional_args=["[--purge-user-data --yes]"], permission="DESTRUCTIVE"),
            CommandSpec("clear", "core", "Clear the visible terminal screen (aliases: cls, Ctrl+L)"),
            CommandSpec("history", "core", "Display session command history"),
            CommandSpec("exit", "core", "Close the OpenClone terminal session"),
            # 02. WORKSPACE
            CommandSpec("workspace", "workspace", "Display or switch active workspace directory", optional_args=["[path|inspect]"]),
            CommandSpec("workspace inspect", "workspace", "Inspect active workspace, project, and Git repository"),
            CommandSpec("projects list", "workspace", "List detected project stack and metadata"),
            CommandSpec("projects inspect", "workspace", "Inspect project languages, frameworks, and scripts"),
            CommandSpec("projects analyze", "workspace", "Run full reverse-engineering project analysis"),
            CommandSpec("projects create", "workspace", "Initialize a governed OpenClone project", optional_args=["--name <name>"], permission="WRITE"),
            # 03. ENGINEERING
            CommandSpec("engineering domains", "engineering", "List registered engineering domains"),
            CommandSpec("engineering inspect", "engineering", "Assess workspace engineering capabilities"),
            # 04. AI & INTELLIGENCE
            CommandSpec("agents list", "ai", "List registered AI engineering specialists"),
            CommandSpec("agents inspect", "ai", "Inspect a specialist agent", required_args=["<agent>"]),
            CommandSpec("agents run", "ai", "Route and execute an engineering task", required_args=["<task>"], permission="EXECUTE"),
            CommandSpec("skills list", "ai", "List registered engineering skills"),
            CommandSpec("skills inspect", "ai", "Inspect a workspace SKILL.md", required_args=["<skill>"]),
            CommandSpec("skills validate", "ai", "Validate workspace skill modules"),
            CommandSpec("prompt list", "ai", "List registered prompt templates"),
            CommandSpec("prompt create", "ai", "Create and validate a structured prompt", permission="WRITE"),
            CommandSpec("prompt validate", "ai", "Validate a prompt template", required_args=["<id>"]),
            CommandSpec("prompt optimize", "ai", "Analyze and optimize a prompt", required_args=["<id|text>"]),
            CommandSpec("prompt execute", "ai", "Execute a prompt template", required_args=["<id>"], permission="EXECUTE"),
            CommandSpec("prompt history", "ai", "Inspect prompt registry and execution history"),
            CommandSpec("ai providers", "ai", "List AI providers (OpenAI, Claude, Gemini, Kimi, Qwen)"),
            CommandSpec("ai status", "ai", "Check AI provider configuration status"),
            CommandSpec("ai test", "ai", "Test live API connectivity for a provider", required_args=["<provider|all>"], permission="EXECUTE"),
            CommandSpec("ai models", "ai", "Discover or view configured models", optional_args=["[provider]"]),
            CommandSpec("ai default", "ai", "View or set default AI provider", optional_args=["[set <provider>]"]),
            CommandSpec("ai compare", "ai", "Compare parallel responses across AI providers", required_args=["<prompt>"], permission="EXECUTE"),
            CommandSpec("ask", "ai", "Execute a prompt via configured AI provider or intelligent routing", required_args=["<prompt>"], permission="EXECUTE"),
            CommandSpec("research", "ai", "Run multi-model research with web source retrieval", required_args=["<topic>"], permission="EXECUTE"),
            CommandSpec("open", "ai", "Open ChatGPT, Claude, Gemini, Kimi, or Qwen in browser", required_args=["<target>"]),
            # 05. DESIGN
            CommandSpec("design inspect", "design", "Inspect domain design direction and component specs"),
            CommandSpec("design generate", "design", "Generate 16 project design docs and DESIGN_TOKENS.json", permission="WRITE"),
            CommandSpec("design audit", "design", "Run accessibility and motion design audits"),
            # 06. DATA & DATABASE
            CommandSpec("database providers", "database", "List supported database providers (Neon, Supabase, Render, D1, Turso, MongoDB, SQLite)"),
            CommandSpec("database status", "database", "Check database connection status", optional_args=["[provider]"]),
            CommandSpec("database schema", "database", "Recommend default Drizzle + Zod database schema"),
            CommandSpec("database migrate", "database", "Validate or run database migrations", optional_args=["[--approved]"], permission="EXECUTE"),
            # 07. SECURITY & QUALITY
            CommandSpec("auth status", "security", "Inspect authentication providers and security posture"),
            CommandSpec("auth verify", "security", "Run horizontal, vertical, and cross-tenant escalation tests"),
            CommandSpec("test run", "security", "Execute automated verification tests", permission="EXECUTE"),
            CommandSpec("check all", "security", "Run workspace diagnostics"),
            CommandSpec("security scan", "security", "Run zero-trust secret scanner on tracked files", permission="EXECUTE"),
            # 08. INTEGRATIONS
            CommandSpec("providers list", "integrations", "List configured integration providers"),
            CommandSpec("providers test", "integrations", "Probe configured provider connectivity", permission="EXECUTE"),
            CommandSpec("mcp inspect", "integrations", "Inspect .mcp.json servers and entry points"),
            CommandSpec("plugins validate", "integrations", "Validate plugin manifests and referenced paths"),
            CommandSpec("connections list", "integrations", "List GitHub, Vercel, and Render account connections"),
            CommandSpec("connect", "integrations", "Connect ChatGPT, Claude, OpenAI, GitHub, Vercel, or Render", required_args=["<provider>"], permission="WRITE"),
            CommandSpec("disconnect", "integrations", "Disconnect a configured provider", required_args=["<provider>"], permission="WRITE"),
            CommandSpec("models", "ai", "List discovered models for active or specified provider", optional_args=["[chatgpt|claude|openai]"]),
            CommandSpec("audit", "security", "Run capability verification and preservation audit"),
            # 09. INFRASTRUCTURE
            CommandSpec("storage status", "infrastructure", "Inspect storage providers (Cloudinary, R2, Supabase, S3, Local)"),
            CommandSpec("email status", "infrastructure", "Inspect email providers (Resend, SMTP)"),
            CommandSpec("cache status", "infrastructure", "Inspect cache providers (Upstash Redis, Memory)"),
            CommandSpec("jobs status", "infrastructure", "Inspect background job queues (Inngest, Trigger.dev, Dev)"),
            CommandSpec("infrastructure inspect", "infrastructure", "Validate unified application infrastructure profile"),
            CommandSpec("infrastructure plan", "infrastructure", "Generate free-tier-first infrastructure profile"),
            CommandSpec("budget limits", "infrastructure", "Display verified free-tier provider limits"),
            # 10. VERSION CONTROL
            CommandSpec("git status", "git", "Inspect Git repository and working tree"),
            CommandSpec("git diff", "git", "Analyze changed files and diff categories"),
            CommandSpec("git branches", "git", "List Git branches"),
            CommandSpec("git review", "git", "Run Git-aware diff code review"),
            CommandSpec("git commit", "git", "Prepare or create an approval-gated Git commit", optional_args=["[--approved]"], permission="WRITE"),
            CommandSpec("git push", "git", "Push commits to remote with explicit approval", optional_args=["[--approved]"], permission="DESTRUCTIVE"),
            CommandSpec("github connect", "git", "Authenticate GitHub via official `gh` CLI browser OAuth", optional_args=["[--ssh]"], permission="WRITE"),
            CommandSpec("github status", "git", "Verify GitHub account connectivity"),
            CommandSpec("github account", "git", "Show authenticated GitHub account metadata"),
            CommandSpec("github accounts", "git", "List all authenticated GitHub accounts"),
            CommandSpec("github account add", "git", "Add another GitHub account via `gh auth login`", optional_args=["[--ssh]"], permission="WRITE"),
            CommandSpec("github account switch", "git", "Switch active GitHub account via `gh auth switch`", required_args=["<username>"], permission="WRITE"),
            CommandSpec("github repos", "git", "List accessible GitHub repositories via `gh`"),
            CommandSpec("github repositories", "git", "Discover accessible GitHub repositories"),
            CommandSpec("github repo inspect", "git", "Inspect a GitHub repository", required_args=["<owner/repo>"]),
            CommandSpec("github repo create", "git", "Create a GitHub repository", required_args=["<name>"], optional_args=["[--public|--private]"], permission="WRITE"),
            CommandSpec("github open", "git", "Open GitHub in Google Chrome"),
            CommandSpec("github disconnect", "git", "Disconnect GitHub account", permission="WRITE"),
            CommandSpec("browser status", "integrations", "Inspect browser manager and installed browsers"),
            CommandSpec("browser list", "integrations", "List supported browsers and availability"),
            CommandSpec("browser detect", "integrations", "Detect Chrome, Edge, Firefox, and Brave executables"),
            CommandSpec("browser default", "integrations", "View or set default browser", optional_args=["[chrome|edge|firefox|brave]"], permission="WRITE"),
            CommandSpec("browser profiles", "integrations", "Inspect configured browser profile"),
            CommandSpec("browser configure", "integrations", "Configure default browser or profile", optional_args=["[--default <b>] [--browser <b>] [--profile <p>]"], permission="WRITE"),
            CommandSpec("browser open", "integrations", "Open registered application in browser", required_args=["<application>"]),
            CommandSpec("apps list", "integrations", "List built-in and custom registered web applications"),
            CommandSpec("apps inspect", "integrations", "Inspect registered application metadata", required_args=["<application>"]),
            CommandSpec("apps open", "integrations", "Open registered application in configured browser", required_args=["<application>"], optional_args=["[--browser <b>] [--profile <p>]"]),
            CommandSpec("apps register", "integrations", "Register a custom HTTPS web application", required_args=["--id <id> --url <https://...>"], permission="WRITE"),
            CommandSpec("apps configure", "integrations", "Configure application browser or profile", required_args=["<application>"], permission="WRITE"),
            CommandSpec("apps remove", "integrations", "Remove a custom registered application", required_args=["<application>"], permission="WRITE"),
            CommandSpec("apps status", "integrations", "Inspect application launch and authentication status", optional_args=["[application]"]),
            CommandSpec("chatgpt connect", "ai", "Authenticate via official Sign in with ChatGPT OAuth", optional_args=["[--plan-usage]"], permission="WRITE"),
            CommandSpec("chatgpt status", "ai", "Inspect ChatGPT account & plan usage status"),
            CommandSpec("chatgpt models", "ai", "List models available for ChatGPT plan usage"),
            CommandSpec("chatgpt test", "ai", "Verify ChatGPT plan inference (when granted)", optional_args=["[prompt]"], permission="EXECUTE"),
            CommandSpec("chatgpt usage", "ai", "Display ChatGPT plan usage summary"),
            CommandSpec("chatgpt accounts", "ai", "List connected ChatGPT accounts"),
            CommandSpec("chatgpt account switch", "ai", "Switch active ChatGPT account", required_args=["<account-id>"], permission="WRITE"),
            CommandSpec("chatgpt disconnect", "ai", "Disconnect ChatGPT account", permission="WRITE"),
            CommandSpec("chatgpt open", "ai", "Open ChatGPT in Google Chrome"),
            CommandSpec("claude connect", "ai", "Connect Claude via Claude Code CLI or Anthropic API", optional_args=["[--api-key <key>] [--sso] [--console]"], permission="WRITE"),
            CommandSpec("claude status", "ai", "Check Claude CLI and Anthropic API status"),
            CommandSpec("claude models", "ai", "Discover available Claude models"),
            CommandSpec("claude test", "ai", "Test Claude response generation", optional_args=["[prompt]"], permission="EXECUTE"),
            CommandSpec("claude config", "ai", "Configure default Claude model", optional_args=["[--model <model>]"], permission="WRITE"),
            CommandSpec("claude accounts", "ai", "List configured Claude API accounts"),
            CommandSpec("claude account switch", "ai", "Switch active Claude API account", required_args=["<account-id>"], permission="WRITE"),
            CommandSpec("claude disconnect", "ai", "Disconnect Claude CLI and API credentials", permission="WRITE"),
            CommandSpec("provider list", "ai", "List ChatGPT, Claude, and OpenAI provider connection states"),
            CommandSpec("provider use", "ai", "Select active AI provider", required_args=["<chatgpt|claude|openai>"], permission="WRITE"),
            CommandSpec("openai connect", "ai", "Configure OpenAI API key in secure storage", optional_args=["[--key <key>]"], permission="WRITE"),
            CommandSpec("openai status", "ai", "Check OpenAI API authentication status"),
            CommandSpec("openai models", "ai", "Discover available OpenAI API models"),
            CommandSpec("openai test", "ai", "Test OpenAI Responses API inference", optional_args=["[prompt]"], permission="EXECUTE"),
            CommandSpec("openai disconnect", "ai", "Remove stored OpenAI API key", permission="WRITE"),
            # 11. DEPLOYMENT
            CommandSpec("vercel connect", "deployment", "Connect Vercel account via `vercel login` or VERCEL_TOKEN", optional_args=["[--token <token>]"], permission="WRITE"),
            CommandSpec("vercel status", "deployment", "Inspect Vercel account and project configuration"),
            CommandSpec("vercel projects", "deployment", "List accessible Vercel projects"),
            CommandSpec("vercel inspect", "deployment", "Inspect workspace framework and Vercel config"),
            CommandSpec("vercel deploy", "deployment", "Deploy workspace to Vercel (preview or approval-gated production)", optional_args=["[preview|production] [--approved]"], permission="EXECUTE"),
            CommandSpec("vercel open", "deployment", "Open Vercel dashboard in Google Chrome"),
            CommandSpec("vercel disconnect", "deployment", "Disconnect Vercel account", permission="WRITE"),
            CommandSpec("render status", "deployment", "Inspect Render account and blueprint configuration"),
            CommandSpec("ship --dry-run", "deployment", "Preview unified release plan without mutating"),
            CommandSpec("ship preview", "deployment", "Execute preview deployment workflow", permission="EXECUTE"),
            CommandSpec("ship production", "deployment", "Execute approval-gated production deployment", optional_args=["--approved"], permission="DESTRUCTIVE"),
            # 12. AUTOMATION
            CommandSpec("workflows list", "automation", "List registered engineering workflows"),
            CommandSpec("workflows run", "automation", "Route a requirement through engineering workflows", required_args=["<requirement>"], permission="EXECUTE"),
            CommandSpec("runtime status", "automation", "Check running local development services"),
            CommandSpec("runtime start", "automation", "Start a managed local development service", permission="EXECUTE"),
            CommandSpec("runtime stop", "automation", "Stop managed local development services", permission="EXECUTE"),
            # 13. DISTRIBUTION
            CommandSpec("registry", "distribution", "Inspect centralized OpenClone registries"),
            # 14. DOCUMENTATION
            CommandSpec("logs", "documentation", "Inspect redacted workspace logs"),
            CommandSpec("logs errors", "documentation", "Filter workspace logs for ERROR entries"),
            CommandSpec("report", "documentation", "Generate consolidated workspace diagnostics report"),
        ]
        for s in seeds:
            self.register(s)


class CommandParser:
    @staticmethod
    def parse(raw_line: str) -> List[str]:
        return shlex.split(raw_line.strip())


class CommandValidator:
    @staticmethod
    def validate(spec: CommandSpec, args: List[str]) -> Dict[str, Any]:
        non_flag = [a for a in args if not a.startswith("-")]
        if len(non_flag) < len(spec.required_args):
            missing = spec.required_args[len(non_flag) :]
            return {
                "valid": False,
                "error": f"Missing required argument(s) for '{spec.command_id}': {' '.join(missing)}",
            }
        return {"valid": True}


class CommandAliasManager:
    ALIASES: Dict[str, str] = {
        "?": "help",
        "hi": "help",
        "hello": "help",
        "hii": "help",
        "q": "exit",
        "quit": "exit",
        "cls": "clear",
        "st": "status",
        "diag": "doctor",
        "dash": "dashboard",
    }

    @classmethod
    def resolve(cls, token: str) -> str:
        return cls.ALIASES.get(token.lower(), token.lower())


class CommandHistoryManager:
    def __init__(self, history_file: Optional[Path] = None) -> None:
        self.history_file = history_file
        self.items: List[str] = []
        if self.history_file and self.history_file.exists():
            try:
                self.items = [l for l in self.history_file.read_text(encoding="utf-8").splitlines() if l.strip()][-200:]
            except OSError:
                self.items = []

    def add(self, line: str) -> None:
        self.items.append(line)
        if self.history_file:
            try:
                self.history_file.parent.mkdir(parents=True, exist_ok=True)
                with open(self.history_file, "a", encoding="utf-8") as fp:
                    fp.write(line + "\n")
            except OSError:
                pass


class CommandCompletionManager:
    def __init__(self, registry: CommandRegistry) -> None:
        self.registry = registry

    def complete(self, prefix: str) -> List[str]:
        p = prefix.strip().lower()
        return [cid for cid in self.registry.all_ids() if cid.startswith(p)]

    def suggest(self, bad_command: str, n: int = 3) -> List[str]:
        return difflib.get_close_matches(bad_command.strip().lower(), self.registry.all_ids(), n=n)


class CommandPermissionManager:
    DESTRUCTIVE_TOKENS = {"delete", "reset", "remove", "force", "push"}

    @classmethod
    def classify(cls, tokens: List[str], spec: Optional[CommandSpec] = None) -> str:
        low = {t.lower() for t in tokens}
        if low & cls.DESTRUCTIVE_TOKENS or any(t.startswith("--force") for t in tokens):
            return "DESTRUCTIVE"
        if spec:
            return spec.permission
        if low & {"run", "test", "build", "start", "stop", "execute", "scan"}:
            return "EXECUTE"
        if low & {"create", "update", "configure", "generate", "optimize", "commit"}:
            return "WRITE"
        return "READ"


@dataclass
class CommandExecutionContext:
    workspace_root: Path
    verbose: bool = False
    as_json: bool = False


class CommandOutputFormatter:
    STATUSES = (
        "SUCCESS",
        "WARNING",
        "ERROR",
        "INFO",
        "RUNNING",
        "COMPLETED",
        "BLOCKED",
        "NOT_CONFIGURED",
        "NOT_IMPLEMENTED",
    )

    @staticmethod
    def format_status(status: str, message: str) -> str:
        s = status.upper()
        if s not in CommandOutputFormatter.STATUSES:
            s = "INFO"
        return f"[{s}] {message}"


class CommandHelpManager:
    """Structured multi-group and per-command help renderer."""

    GROUP_ALIASES: Dict[str, str] = {
        "projects": "workspace",
        "workspaces": "workspace",
        "providers": "ai",
        "agents": "ai",
        "skills": "ai",
        "prompt": "ai",
        "prompts": "ai",
        "tools": "engineering",
        "quality": "security",
        "db": "database",
        "vcs": "git",
        "deploy": "deployment",
        "docs": "documentation",
    }

    def __init__(self, registry: CommandRegistry, theme: Optional[TerminalTheme] = None) -> None:
        self.registry = registry
        self.theme = theme or TerminalTheme()

    @staticmethod
    def _term_width() -> int:
        try:
            cols = shutil.get_terminal_size((100, 24)).columns
            return max(60, min(cols, 140))
        except Exception:
            return 100

    @classmethod
    def _format_command_row(cls, command_id: str, description: str, width: Optional[int] = None) -> List[str]:
        w = width or cls._term_width()
        col = 26
        prefix = f"  {command_id.ljust(col - 2)} "
        avail = max(24, w - col)
        wrapped = textwrap.wrap(description or "", width=avail) or [""]
        rows = [prefix + wrapped[0]]
        indent = " " * (col + 1)
        for cont in wrapped[1:]:
            rows.append(indent + cont)
        return rows

    def render_root_help(self, version: Optional[str] = None) -> str:
        if version is None:
            try:
                import openclone as _oc
                version = _oc.__version__
            except Exception:
                version = "1.0.0"
        width = self._term_width()
        lines = [
            f"{self.theme.gold('OPENCLONE')} {self.theme.white('v' + version)} — Universal Engineering Framework CLI",
            "Organized engineering command environment. Type `help <category>`, `help <command>`, or `<command> --help`.",
            "",
        ]
        for grp in self.registry.groups.list_all():
            cmds = self.registry.list_all(group=grp["slug"])
            if not cmds:
                continue
            lines.append(self.theme.gold(f"{grp['label']} ({len(cmds)})"))
            for c in cmds:
                lines.extend(self._format_command_row(c.command_id, c.description, width=width))
            lines.append("")
        lines.append("Examples:")
        lines.append("  openclone> help database")
        lines.append("  openclone> database migrate --help")
        lines.append("  openclone> agents list")
        lines.append("  openclone> ship --dry-run")
        return "\n".join(lines)

    def render_group_help(self, group_slug: str) -> Optional[str]:
        slug = (group_slug or "").strip().lower()
        slug = self.GROUP_ALIASES.get(slug, slug)
        grp = self.registry.groups.get(slug)
        if not grp:
            return None
        width = self._term_width()
        cmds = self.registry.list_all(group=slug)
        lines = [
            self.theme.gold(f"{grp['label']} ({len(cmds)})"),
            grp["description"],
            "",
        ]
        for c in cmds:
            lines.extend(self._format_command_row(c.command_id, c.description, width=width))
        return "\n".join(lines)

    def render_command_help(self, spec: CommandSpec) -> str:
        req = " ".join(spec.required_args) if spec.required_args else "(none)"
        opt = " ".join(spec.optional_args) if spec.optional_args else "(none)"
        lines = [
            f"{self.theme.gold(spec.command_id)}  [{spec.group.upper()} | {spec.permission}]",
            f"  {spec.description}",
            f"  Required args : {req}",
            f"  Optional args : {opt}",
        ]
        if spec.examples:
            lines.append("  Examples:")
            for ex in spec.examples:
                lines.append(f"    {ex}")
        return "\n".join(lines)


class CommandDispatcher:
    def __init__(self, registry: CommandRegistry) -> None:
        self.registry = registry

    def match(self, tokens: List[str]) -> Tuple[Optional[CommandSpec], List[str]]:
        if len(tokens) >= 2:
            two = f"{tokens[0]} {tokens[1]}".lower()
            spec = self.registry.get(two)
            if spec:
                return spec, tokens[2:]
        if tokens:
            one = tokens[0].lower()
            spec = self.registry.get(one)
            if spec:
                return spec, tokens[1:]
        return None, tokens
