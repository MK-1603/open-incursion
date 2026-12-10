"""Shared Core Bridge & Controlled Tab Sessions for OpenClone Desktop Terminal."""
from __future__ import annotations

import io
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Dict, List, Optional

import openclone
from src.openclone.accounts.provider_router import UnifiedProviderRouter
from src.openclone.accounts.registry import UnifiedProviderRegistry
from src.openclone.core.runtime_paths import describe_runtime_layout, ensure_user_data_layout
from src.openclone.desktop.conpty import ConPtySession
from src.openclone.desktop.shells import (
    ShellInfo,
    detect_installed_shells,
    get_preferred_shell,
    set_preferred_shell,
)
from src.openclone.intelligence.hub import IntelligenceHub
from src.openclone.lifecycle_checks import DiagnosticManager, InstallationStateManager
from src.openclone.terminal.command_registry import CommandRegistry
from src.openclone.terminal.components import TerminalTheme
from src.openclone.terminal.shell import OpenCloneShell


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_CONFIG_LOCK = threading.Lock()


def strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text or "")


def atomic_write_json(target: Path, payload: Dict[str, Any]) -> None:
    """Thread-safe atomic JSON write shared between CLI and Desktop."""
    with _CONFIG_LOCK:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(target)


class TerminalTabSession:
    """Represents one terminal tab (OpenClone Console or ConPTY-backed system shell)."""

    SYSTEM_SHELLS = ("git-bash", "powershell", "pwsh", "cmd")

    def __init__(
        self,
        tab_id: str,
        title: str,
        workspace_root: Path,
        *,
        mode: str = "openclone",  # openclone | git-bash | powershell | pwsh | cmd
    ) -> None:
        self.tab_id = tab_id
        self.title = title
        self.workspace_root = workspace_root.resolve()
        self.mode = mode
        self.history: List[str] = []
        self.output_lines: List[str] = []
        self.output_queue: "queue.Queue[str]" = queue.Queue()
        self._proc: Optional[subprocess.Popen] = None
        self._conpty: Optional[ConPtySession] = None
        self._reader_thread: Optional[threading.Thread] = None
        self._closed = False
        self.shell = OpenCloneShell(
            workspace_root=self.workspace_root,
            theme=TerminalTheme(no_color=True),
            output_fn=self._append_output,
        )

    def _append_output(self, text: str) -> None:
        clean = strip_ansi(str(text))
        self.output_lines.append(clean)
        self.output_queue.put(clean)

    def start_system_shell(self) -> bool:
        if self.mode not in self.SYSTEM_SHELLS:
            return False
        if self._conpty is not None and self._conpty.is_alive():
            return True
        if self._proc is not None and self._proc.poll() is None:
            return True

        shells = detect_installed_shells()
        info = shells.get(self.mode)
        if not info or not info.available:
            msg = info.error if info else f"Shell '{self.mode}' is unavailable."
            self._append_output(f"[ERROR] {msg}")
            return False

        if sys.platform == "win32" and ConPtySession.is_supported():
            try:
                self._conpty = ConPtySession(
                    executable=info.executable,
                    args=info.args,
                    cwd=self.workspace_root,
                    on_output=self._append_output,
                )
                self._conpty.start()
                return True
            except Exception as exc:
                self._conpty = None
                self._append_output(f"[WARN] ConPTY unavailable ({exc}); falling back to piped shell.")

        # Controlled pipe fallback (no shell=True)
        fallback_args = list(info.args)
        if self.mode == "powershell" and "-Command" not in fallback_args:
            fallback_args = ["-NoLogo", "-NoProfile", "-Command", "-"]
        self._proc = subprocess.Popen(
            [info.executable, *fallback_args],
            cwd=str(self.workspace_root),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        def _read_loop() -> None:
            assert self._proc is not None and self._proc.stdout is not None
            for line in self._proc.stdout:
                if self._closed:
                    break
                self._append_output(line.rstrip("\r\n"))

        self._reader_thread = threading.Thread(target=_read_loop, daemon=True)
        self._reader_thread.start()
        return True

    def start_powershell(self) -> bool:
        return self.start_system_shell()

    def resize(self, cols: int, rows: int) -> None:
        if self._conpty is not None:
            self._conpty.resize(cols, rows)

    def write_raw(self, text: str) -> None:
        if self._conpty is not None:
            self._conpty.write(text)
        elif self._proc is not None and self._proc.poll() is None and self._proc.stdin is not None:
            self._proc.stdin.write(text)
            self._proc.stdin.flush()

    def execute(self, command: str) -> int:
        cmd = (command or "").strip()
        if not cmd:
            return 0
        self.history.append(cmd)

        if cmd.lower() in ("clear", "cls"):
            self.output_lines.clear()
            self.output_queue.put("__CLEAR__")
            return 0

        if self.mode in self.SYSTEM_SHELLS:
            if (self._conpty is None or not self._conpty.is_alive()) and (self._proc is None or self._proc.poll() is not None):
                if not self.start_system_shell():
                    return 1
            if self._conpty is not None:
                self._conpty.send_command(cmd)
                return 0
            assert self._proc is not None and self._proc.stdin is not None
            self._append_output(f"{self.mode}> {cmd}")
            self._proc.stdin.write(cmd + "\n")
            self._proc.stdin.flush()
            return 0

        self._append_output(f"OpenClone> {cmd}")
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf):
            rc = self.shell.execute_command(cmd)
        captured = buf.getvalue().strip()
        if captured:
            for ln in captured.splitlines():
                self._append_output(ln)
        return rc

    def interrupt(self) -> None:
        if self._conpty is not None and self._conpty.is_alive():
            self._conpty.interrupt()
            self._append_output("^C")
            return
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
                self._append_output("^C — active process terminated.")
            except Exception:
                pass
        else:
            self._append_output("^C")

    def close(self) -> None:
        self._closed = True
        if self._conpty is not None:
            self._conpty.close()
            self._conpty = None
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=2)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self.shell.cleanup()


class DesktopCoreBridge:
    """Unified access to OpenClone core registries, providers, diagnostics, and tabs."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        ensure_user_data_layout()
        self.command_registry = CommandRegistry()
        self.hub = IntelligenceHub(self.workspace_root)
        self.provider_registry = UnifiedProviderRegistry()
        self.router = UnifiedProviderRouter()
        self.tabs: Dict[str, TerminalTabSession] = {}
        self._tab_counter = 0

    def detect_shells(self) -> Dict[str, ShellInfo]:
        return detect_installed_shells()

    def get_preferred_shell(self) -> str:
        return get_preferred_shell()

    def set_preferred_shell(self, shell_id: str) -> Dict[str, str]:
        return set_preferred_shell(shell_id)

    def create_tab(self, *, title: Optional[str] = None, mode: str = "openclone") -> TerminalTabSession:
        self._tab_counter += 1
        tid = f"tab-{self._tab_counter}"
        labels = {
            "openclone": "OpenClone",
            "git-bash": "Git Bash",
            "powershell": "PowerShell",
            "pwsh": "PowerShell 7",
            "cmd": "CMD",
        }
        tab_title = title or f"{labels.get(mode, mode)} {self._tab_counter}"
        sess = TerminalTabSession(tid, tab_title, self.workspace_root, mode=mode)
        self.tabs[tid] = sess
        return sess

    def close_tab(self, tab_id: str) -> None:
        sess = self.tabs.pop(tab_id, None)
        if sess:
            sess.close()

    def close_all(self) -> None:
        for tid in list(self.tabs.keys()):
            self.close_tab(tid)

    def get_status_bar_info(self) -> Dict[str, str]:
        self.router._load()
        provs = self.router.list_statuses()
        active_id = self.router.default_provider
        active_row = next((p for p in provs if p["provider"] == active_id), None)
        conn_state = "Connected" if (active_row and active_row.get("connected")) else (active_row.get("state", "NOT_CONFIGURED") if active_row else "NOT_CONFIGURED")
        runtime_state = InstallationStateManager(self.workspace_root).detect_state().value
        return {
            "version": openclone.__version__,
            "provider": active_row["display_name"] if active_row else active_id,
            "model": self.router.default_model or "default",
            "connection": conn_state,
            "runtime": runtime_state,
        }

    def get_sidebar_data(self, section: str) -> str:
        sec = section.lower()
        if sec == "overview":
            return json.dumps(
                {
                    "version": openclone.__version__,
                    "workspace": str(self.workspace_root),
                    "status_bar": self.get_status_bar_info(),
                    "commands": len(self.command_registry.list_all()),
                },
                indent=2,
            )
        if sec == "agents":
            return json.dumps({"agents": self.hub.agent_registry.list_all()}, indent=2, default=str)
        if sec == "skills":
            sdir = self.workspace_root / "skills"
            skills = sorted(p.parent.name for p in sdir.glob("*/SKILL.md")) if sdir.is_dir() else []
            return json.dumps({"count": len(skills), "skills": skills}, indent=2)
        if sec == "providers":
            return json.dumps(
                {
                    "active_provider": self.router.default_provider,
                    "providers": self.router.list_statuses(),
                },
                indent=2,
            )
        if sec == "projects":
            return json.dumps(
                {
                    "workspace": str(self.workspace_root),
                    "manifests": [m for m in ("pyproject.toml", "package.json", "PROJECT.md") if (self.workspace_root / m).exists()],
                },
                indent=2,
            )
        if sec == "registry":
            return json.dumps(
                {
                    "commands": len(self.command_registry.list_all()),
                    "groups": self.command_registry.groups.list_all(),
                },
                indent=2,
            )
        if sec == "logs":
            logs_dir = Path(describe_runtime_layout()["logs_dir"])
            files = sorted(p.name for p in logs_dir.glob("*")) if logs_dir.is_dir() else []
            return json.dumps({"logs_dir": str(logs_dir), "files": files}, indent=2)
        if sec == "settings":
            return json.dumps(describe_runtime_layout(), indent=2)
        return "{}"
