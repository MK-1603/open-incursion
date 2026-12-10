"""Reusable, zero-dependency terminal UI components for OpenClone 3.0."""
from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import shutil
import sys
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import openclone

TAGLINE = "Build. Engineer. Test. Improve."


class TerminalTheme:
    """Color and width helper respecting NO_COLOR, CI, and non-TTY streams."""

    def __init__(self, *, no_color: Optional[bool] = None, stream: Any = None) -> None:
        self.stream = stream or sys.stdout
        env_no_color = bool(os.environ.get("NO_COLOR")) or os.environ.get("TERM") == "dumb"
        is_tty = bool(getattr(self.stream, "isatty", lambda: False)())
        self.use_color = (not env_no_color and is_tty) if no_color is None else (not no_color and not env_no_color)

    @property
    def width(self) -> int:
        cols = shutil.get_terminal_size((96, 24)).columns
        return max(60, min(cols, 120))

    def _wrap(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.use_color else text

    def white(self, text: str) -> str:
        return self._wrap("97;1", text)

    def gray(self, text: str) -> str:
        return self._wrap("90", text)

    def gold(self, text: str) -> str:
        return self._wrap("93;1", text)

    def green(self, text: str) -> str:
        return self._wrap("92", text)

    def red(self, text: str) -> str:
        return self._wrap("91;1", text)


class SessionInformation:
    """Captures active runtime, environment, and workspace metadata without exposing secrets."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        self.version = openclone.__version__
        self.python_version = platform.python_version()
        self.os_name = f"{platform.system()} {platform.release()}"
        self.environment = "CI" if os.environ.get("CI") else ("interactive-tty" if sys.stdout.isatty() else "non-interactive")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "framework": "OpenClone",
            "version": self.version,
            "tagline": TAGLINE,
            "environment": self.environment,
            "workspace": str(self.workspace_root),
            "python": self.python_version,
            "platform": self.os_name,
        }


class BannerRenderer:
    """Renders the branded OpenClone ASCII startup banner."""

    ASCII_LOGO = (
        "  ___                   ____ _                  ",
        " / _ \\ _ __   ___ _ __ / ___| | ___  _ __   ___ ",
        "| | | | '_ \\ / _ \\ '_ \\ |   | |/ _ \\| '_ \\ / _ \\",
        "| |_| | |_) |  __/ | | | |___| | (_) | | | |  __/",
        " \\___/| .__/ \\___|_| |_|\\____|_|\\___/|_| |_|\\___|",
        "      |_|                                        ",
    )

    def __init__(self, theme: Optional[TerminalTheme] = None) -> None:
        self.theme = theme or TerminalTheme()

    def render(self, session: SessionInformation, mode: str = "full") -> str:
        w = max(40, min(self.theme.width, 88))

        def _center_plain(text: str, style_fn: Optional[Callable[[str], str]] = None) -> str:
            clipped = text[:w] if len(text) > w else text
            pad = max(0, (w - len(clipped)) // 2)
            styled = style_fn(clipped) if style_fn is not None else clipped
            return f"{' ' * pad}{styled}"

        logo_lines = [_center_plain(line, self.theme.gold) for line in self.ASCII_LOGO]

        if mode == "compact":
            return "\n".join([
                *logo_lines,
                _center_plain("UNIVERSAL ENGINEERING FRAMEWORK", self.theme.white),
            ])

        return "\n".join([
            "",
            *logo_lines,
            "",
            _center_plain("UNIVERSAL ENGINEERING FRAMEWORK", self.theme.white),
            _center_plain("BUILD · ENGINEER · TEST · IMPROVE", self.theme.gray),
            "",
        ])


class ResultRenderer:
    """Standardized COMMAND RESULT summary box."""

    def __init__(self, theme: Optional[TerminalTheme] = None) -> None:
        self.theme = theme or TerminalTheme()

    def render(self, command: str, status: str, duration_s: float, results: str) -> str:
        w = max(56, min(self.theme.width, 72))
        inner = w - 2
        header_title = "─ COMMAND RESULT "
        top = self.theme.gray(f"╭{header_title}{'─' * max(1, inner - len(header_title))}╮")
        bot = self.theme.gray(f"╰{'─' * inner}╯")

        def _row(label: str, val: str) -> str:
            text = f"{label.ljust(10)} : {val}"
            if len(text) > inner - 2:
                text = text[: inner - 5] + "..."
            pad = max(0, inner - 2 - len(text))
            return f"{self.theme.gray('│')} {text}{' ' * pad} {self.theme.gray('│')}"

        return "\n".join([
            top,
            _row("Command", command),
            _row("Status", status),
            _row("Duration", f"{duration_s:.2f}s"),
            _row("Results", results.splitlines()[0] if results else ""),
            bot,
        ])


class TableRenderer:
    """Aligned ASCII table renderer responsive to terminal width."""

    def __init__(self, theme: Optional[TerminalTheme] = None) -> None:
        self.theme = theme or TerminalTheme()

    def render(self, headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> str:
        str_rows = [[str(c) for c in r] for r in rows]
        widths = [len(str(h)) for h in headers]
        for r in str_rows:
            for idx, val in enumerate(r):
                if idx < len(widths):
                    widths[idx] = max(widths[idx], len(val))
        sep = "  "
        head_line = sep.join(self.theme.white(str(h).ljust(widths[i])) for i, h in enumerate(headers))
        div_line = self.theme.gray(sep.join("-" * w for w in widths))
        body = [sep.join(val.ljust(widths[i]) for i, val in enumerate(r)) for r in str_rows]
        return "\n".join([head_line, div_line, *body])


class SuccessRenderer:
    def __init__(self, theme: Optional[TerminalTheme] = None) -> None:
        self.theme = theme or TerminalTheme()

    def render(self, message: str) -> str:
        return f"{self.theme.green('[OK]')} {message}"


class WarningRenderer:
    def __init__(self, theme: Optional[TerminalTheme] = None) -> None:
        self.theme = theme or TerminalTheme()

    def render(self, message: str) -> str:
        return f"{self.theme.gold('[WARN]')} {message}"


class ErrorRenderer:
    def __init__(self, theme: Optional[TerminalTheme] = None) -> None:
        self.theme = theme or TerminalTheme()

    def render(self, message: str, suggestion: Optional[str] = None) -> str:
        out = f"{self.theme.red('[ERROR]')} {message}"
        if suggestion:
            out += f"\n  {self.theme.gold('Hint:')} {suggestion}"
        return out


class ProgressIndicator:
    def __init__(self, total: int, label: str = "Progress", theme: Optional[TerminalTheme] = None) -> None:
        self.total = max(1, total)
        self.label = label
        self.theme = theme or TerminalTheme()

    def render(self, current: int) -> str:
        clamped = max(0, min(current, self.total))
        pct = int((clamped / self.total) * 100)
        bar_w = 24
        filled = int((clamped / self.total) * bar_w)
        bar = "#" * filled + "-" * (bar_w - filled)
        return f"{self.theme.gray(self.label)} [{self.theme.gold(bar)}] {pct}% ({clamped}/{self.total})"


class Spinner:
    FRAMES = ("|", "/", "-", "\\")

    def __init__(self, label: str = "Working", theme: Optional[TerminalTheme] = None) -> None:
        self.label = label
        self.theme = theme or TerminalTheme()
        self._idx = 0

    def step(self) -> str:
        frame = self.FRAMES[self._idx % len(self.FRAMES)]
        self._idx += 1
        return f"{self.theme.gold(frame)} {self.label}"


class CommandHelpRenderer:
    def __init__(self, theme: Optional[TerminalTheme] = None) -> None:
        self.theme = theme or TerminalTheme()

    def render(self, commands: Sequence[Tuple[str, str, str]]) -> str:
        table = TableRenderer(self.theme)
        return table.render(["Command", "Description", "Example"], commands)


def collect_live_status(workspace_root: Path) -> List[Dict[str, str]]:
    """Probe real OpenClone subsystems honestly (no fabricated READY states)."""
    root = Path(workspace_root).resolve()
    rows: List[Dict[str, str]] = []

    rows.append({"component": "Framework Initialization", "status": "READY", "detail": f"OpenClone v{openclone.__version__}"})

    cfg_path = root / ".openclone" / "config.json"
    rows.append({
        "component": "Configuration",
        "status": "READY" if cfg_path.exists() else "NOT CONFIGURED",
        "detail": str(cfg_path.relative_to(root)) if cfg_path.exists() else "No .openclone/config.json in workspace",
    })

    try:
        from src.openclone.workforce.specialist_catalog import SpecialistCatalog
        count = len(SpecialistCatalog().list_templates())
        rows.append({"component": "Agent Registry", "status": "READY", "detail": f"{count} specialist templates"})
    except Exception as exc:
        rows.append({"component": "Agent Registry", "status": "ERROR", "detail": str(exc)})

    skills_dir = root / "skills"
    skill_cnt = len(list(skills_dir.glob("*/SKILL.md"))) if skills_dir.is_dir() else 0
    rows.append({
        "component": "Skill Registry",
        "status": "READY" if skill_cnt > 0 else "NOT CONFIGURED",
        "detail": f"{skill_cnt} skills discovered",
    })

    mcp_cfg = root / ".mcp.json"
    if mcp_cfg.exists():
        try:
            servers = list((json.loads(mcp_cfg.read_text(encoding="utf-8")).get("mcpServers") or {}).keys())
            rows.append({"component": "MCP Integrations", "status": "READY", "detail": f"{len(servers)} configured ({', '.join(servers)})"})
        except Exception as exc:
            rows.append({"component": "MCP Integrations", "status": "ERROR", "detail": str(exc)})
    else:
        rows.append({"component": "MCP Integrations", "status": "NOT CONFIGURED", "detail": "No .mcp.json in workspace"})

    plugin_ok = (root / "plugin.json").exists()
    rows.append({
        "component": "Plugin Integrations",
        "status": "READY" if plugin_ok else "NOT CONFIGURED",
        "detail": "plugin.json present" if plugin_ok else "No plugin.json in workspace",
    })

    try:
        from src.openclone.engineering.ecosystem_registry import EngineeringRegistry
        depts = len(EngineeringRegistry().list_all())
        rows.append({"component": "Engineering Registry", "status": "READY", "detail": f"{depts} core groups"})
    except Exception as exc:
        rows.append({"component": "Engineering Registry", "status": "ERROR", "detail": str(exc)})

    tools_found = [t for t in ("git", "node", "npm") if shutil.which(t)]
    rows.append({
        "component": "Tool Availability",
        "status": "READY" if len(tools_found) == 3 else "WARNING",
        "detail": ", ".join(tools_found) if tools_found else "None of git/node/npm on PATH",
    })

    ws_ok = (root / "PROJECT.md").exists() or (root / ".aisdf").is_dir() or (root / ".openclone").is_dir()
    rows.append({
        "component": "Workspace Detection",
        "status": "READY" if ws_ok else "NOT CONFIGURED",
        "detail": root.name,
    })
    return rows


class StatusPanel:
    """Renders live subsystem status table."""

    def __init__(self, theme: Optional[TerminalTheme] = None) -> None:
        self.theme = theme or TerminalTheme()

    def render(self, status_rows: Sequence[Dict[str, str]]) -> str:
        table = TableRenderer(self.theme)
        formatted = []
        for r in status_rows:
            st = r["status"]
            if st == "READY":
                st_str = self.theme.green(st)
            elif st in ("WARNING", "INITIALIZING", "NOT CONFIGURED"):
                st_str = self.theme.gold(st)
            else:
                st_str = self.theme.red(st)
            formatted.append([r["component"], st_str, r["detail"]])
        return table.render(["Subsystem", "Status", "Detail"], formatted)


class InteractiveMenu:
    """13-item interactive terminal navigation wired to real OpenClone handlers."""

    ITEMS: Tuple[Tuple[str, str], ...] = (
        ("1", "Dashboard"),
        ("2", "Projects"),
        ("3", "Prompt Engineering"),
        ("4", "Engineering Workspace"),
        ("5", "AI Agents"),
        ("6", "Skills"),
        ("7", "Workflows"),
        ("8", "Development Runtime"),
        ("9", "Logs & Monitoring"),
        ("10", "Diagnostics"),
        ("11", "Testing & Quality"),
        ("12", "MCP & Integrations"),
        ("13", "Settings"),
        ("0", "Exit"),
    )

    def __init__(
        self,
        handlers: Dict[str, Callable[[], str]],
        theme: Optional[TerminalTheme] = None,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.handlers = handlers
        self.theme = theme or TerminalTheme()
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.history: List[str] = []

    def search_items(self, query: str) -> List[Tuple[str, str]]:
        q = query.strip().lower()
        return [(k, label) for k, label in self.ITEMS if q in label.lower() or q == k]

    def render_menu(self) -> str:
        numeric = [int(k) for k, _ in self.ITEMS if k.isdigit() and int(k) > 0]
        max_k = max(numeric) if numeric else len(self.ITEMS)
        lines = [self.theme.white(f"Main Navigation (1-{max_k}, /=search, c=clear, h=help, 0/q=exit):")]
        for key, label in self.ITEMS:
            lines.append(f"  {self.theme.gold(key.rjust(2))}. {label}")
        return "\n".join(lines)

    def run(self, max_turns: Optional[int] = None) -> int:
        turns = 0
        while max_turns is None or turns < max_turns:
            turns += 1
            self.output_fn("\n" + self.render_menu())
            try:
                choice = self.input_fn(self.theme.gold("openclone> ")).strip()
            except (EOFError, KeyboardInterrupt):
                self.output_fn("\nExiting OpenClone terminal.")
                return 0

            if not choice:
                continue
            self.history.append(choice)
            low = choice.lower()
            if low in ("0", "q", "quit", "exit"):
                self.output_fn(SuccessRenderer(self.theme).render("Session closed."))
                return 0
            if low in ("c", "clear"):
                self.output_fn("\033[2J\033[H" if self.theme.use_color else "\n" * 2)
                continue
            if low in ("h", "help", "?"):
                self.output_fn(self.render_menu())
                continue
            if low.startswith("/") or low == "s":
                query = choice[1:].strip() if low.startswith("/") else ""
                if not query:
                    try:
                        query = self.input_fn(self.theme.gold("search> ")).strip()
                    except (EOFError, KeyboardInterrupt):
                        continue
                matches = self.search_items(query)
                if not matches:
                    self.output_fn(WarningRenderer(self.theme).render(f"No menu items matching '{query}'."))
                else:
                    for key, label in matches:
                        self.output_fn(f"  {self.theme.gold(key.rjust(2))}. {label}")
                continue
            if choice in self.handlers:
                try:
                    self.output_fn(self.handlers[choice]())
                except Exception as exc:
                    self.output_fn(ErrorRenderer(self.theme).render(str(exc)))
            else:
                self.output_fn(ErrorRenderer(self.theme).render(f"Invalid selection: '{choice}'", "Enter 1-13, /query, c, h, or 0/q."))
        return 0
