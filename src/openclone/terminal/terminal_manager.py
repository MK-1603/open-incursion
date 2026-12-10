"""Centralized TerminalManager for cross-platform screen clearing and capability detection."""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import os
import sys
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional


@dataclass
class TerminalCapabilities:
    platform_name: str
    terminal_kind: str  # windows-terminal | powershell | windows-cmd | unix-tty | macos-terminal | fallback
    is_tty: bool
    supports_ansi: bool
    supports_win32_console: bool


class _COORD(ctypes.Structure):
    _fields_ = [("X", ctypes.wintypes.SHORT), ("Y", ctypes.wintypes.SHORT)]


class _SMALL_RECT(ctypes.Structure):
    _fields_ = [
        ("Left", ctypes.wintypes.SHORT),
        ("Top", ctypes.wintypes.SHORT),
        ("Right", ctypes.wintypes.SHORT),
        ("Bottom", ctypes.wintypes.SHORT),
    ]


class _CONSOLE_SCREEN_BUFFER_INFO(ctypes.Structure):
    _fields_ = [
        ("dwSize", _COORD),
        ("dwCursorPosition", _COORD),
        ("wAttributes", ctypes.wintypes.WORD),
        ("srWindow", _SMALL_RECT),
        ("dwMaximumWindowSize", _COORD),
    ]


class TerminalManager:
    """Manages terminal capability detection, full-screen clearing, and prompt refresh without spawning shells."""

    ANSI_CLEAR_HOME = "\033[2J\033[3J\033[H"

    def __init__(
        self,
        *,
        stream: Any = None,
        env: Optional[Dict[str, str]] = None,
        platform_name: Optional[str] = None,
        output_fn: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.stream = stream or sys.stdout
        self._env = env if env is not None else dict(os.environ)
        self._platform = platform_name or sys.platform
        self._output_fn = output_fn

    def detect_capabilities(self) -> TerminalCapabilities:
        is_tty = bool(getattr(self.stream, "isatty", lambda: False)())
        term = (self._env.get("TERM") or "").strip().lower()
        term_program = (self._env.get("TERM_PROGRAM") or "").strip().lower()
        wt_session = bool(self._env.get("WT_SESSION"))
        ps_module = bool(self._env.get("PSModulePath"))

        if term == "dumb":
            return TerminalCapabilities(
                platform_name=self._platform,
                terminal_kind="fallback",
                is_tty=is_tty,
                supports_ansi=False,
                supports_win32_console=False,
            )

        if self._platform == "win32":
            if wt_session:
                kind = "windows-terminal"
                ansi = True
            elif ps_module or "pwsh" in term_program or "powershell" in term_program:
                kind = "powershell"
                ansi = is_tty or bool(self._env.get("ANSICON")) or term != ""
            else:
                kind = "windows-cmd"
                ansi = self._enable_windows_vt_mode()
            return TerminalCapabilities(
                platform_name=self._platform,
                terminal_kind=kind,
                is_tty=is_tty,
                supports_ansi=ansi,
                supports_win32_console=is_tty,
            )

        if self._platform == "darwin":
            return TerminalCapabilities(
                platform_name=self._platform,
                terminal_kind="macos-terminal" if is_tty else "fallback",
                is_tty=is_tty,
                supports_ansi=is_tty and term != "dumb",
                supports_win32_console=False,
            )

        return TerminalCapabilities(
            platform_name=self._platform,
            terminal_kind="unix-tty" if is_tty else "fallback",
            is_tty=is_tty,
            supports_ansi=is_tty and term != "dumb",
            supports_win32_console=False,
        )

    @staticmethod
    def _enable_windows_vt_mode() -> bool:
        if sys.platform != "win32":
            return False
        try:
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
            if not handle or handle == -1:
                return False
            mode = ctypes.wintypes.DWORD()
            if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                return False
            # ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
            if mode.value & 0x0004:
                return True
            return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))
        except Exception:
            return False

    @staticmethod
    def _clear_win32_console_buffer() -> bool:
        if sys.platform != "win32":
            return False
        try:
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            handle = kernel32.GetStdHandle(-11)
            if not handle or handle == -1:
                return False
            csbi = _CONSOLE_SCREEN_BUFFER_INFO()
            if not kernel32.GetConsoleScreenBufferInfo(handle, ctypes.byref(csbi)):
                return False
            cells = csbi.dwSize.X * csbi.dwSize.Y
            if cells <= 0:
                return False
            origin = _COORD(0, 0)
            written = ctypes.wintypes.DWORD()
            kernel32.FillConsoleOutputCharacterW(handle, ctypes.c_wchar(" "), cells, origin, ctypes.byref(written))
            kernel32.FillConsoleOutputAttribute(handle, csbi.wAttributes, cells, origin, ctypes.byref(written))
            kernel32.SetConsoleCursorPosition(handle, origin)
            return True
        except Exception:
            return False

    def clear_screen(self) -> Dict[str, Any]:
        """Clear the entire visible terminal screen and scrollback without spawning processes."""
        caps = self.detect_capabilities()
        method = "fallback"

        if self._platform == "win32" and caps.supports_win32_console:
            self._clear_win32_console_buffer()

        if caps.supports_ansi:
            if self._output_fn is not None:
                self._output_fn(self.ANSI_CLEAR_HOME)
            else:
                self.stream.write(self.ANSI_CLEAR_HOME)
                if hasattr(self.stream, "flush"):
                    self.stream.flush()
            method = "ansi-vt"
        elif caps.supports_win32_console and self._clear_win32_console_buffer():
            method = "win32-console"
        else:
            fallback_seq = "\n" * 40
            if self._output_fn is not None:
                self._output_fn(fallback_seq)
            else:
                self.stream.write(fallback_seq)
                if hasattr(self.stream, "flush"):
                    self.stream.flush()
            method = "newline-fallback"

        return {
            "ok": True,
            "method": method,
            "terminal_kind": caps.terminal_kind,
            "platform": caps.platform_name,
        }
