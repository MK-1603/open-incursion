"""Windows ConPTY (PseudoConsole) backend via ctypes for genuine interactive shells."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import Callable, List, Optional


_VT_CONTROL_RE = re.compile(
    r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"  # OSC sequences (window title, etc.)
    r"|\x1b\[[0-9;?]*[A-Za-z]"            # CSI sequences (colors, cursor)
    r"|\x1b[()][AB012]"                   # Charset sequences
    r"|\x1b[=>]"                          # Keypad mode
)


def clean_vt_output(text: str) -> str:
    """Strip VT/OSC control sequences while keeping readable terminal output."""
    cleaned = _VT_CONTROL_RE.sub("", text or "")
    return cleaned.replace("\r\n", "\n").replace("\r", "")


class ConPtySession:
    """Persistent Windows PseudoConsole (ConPTY) interactive terminal session."""

    PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE = 0x00020016
    EXTENDED_STARTUPINFO_PRESENT = 0x00080000
    STARTF_USESTDHANDLES = 0x00000100
    STILL_ACTIVE = 259

    def __init__(
        self,
        executable: str,
        args: Optional[List[str]] = None,
        cwd: Optional[Path] = None,
        cols: int = 120,
        rows: int = 32,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> None:
        if sys.platform != "win32":
            raise RuntimeError("ConPtySession is only supported on Windows.")
        self.executable = executable
        self.args = list(args or [])
        self.cwd = str((cwd or Path.cwd()).resolve())
        self.cols = max(40, int(cols))
        self.rows = max(10, int(rows))
        self.on_output = on_output

        self._k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self._k32.CreatePipe.argtypes = [ctypes.POINTER(wintypes.HANDLE), ctypes.POINTER(wintypes.HANDLE), ctypes.c_void_p, wintypes.DWORD]
        self._k32.CreatePipe.restype = wintypes.BOOL
        self._k32.InitializeProcThreadAttributeList.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.c_size_t)]
        self._k32.InitializeProcThreadAttributeList.restype = wintypes.BOOL
        self._k32.DeleteProcThreadAttributeList.argtypes = [ctypes.c_void_p]
        self._k32.DeleteProcThreadAttributeList.restype = None
        self._k32.ClosePseudoConsole.argtypes = [wintypes.HANDLE]
        self._k32.ClosePseudoConsole.restype = None
        self._k32.CloseHandle.argtypes = [wintypes.HANDLE]
        self._k32.CloseHandle.restype = wintypes.BOOL
        self._k32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self._k32.ReadFile.restype = wintypes.BOOL
        self._k32.WriteFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
        self._k32.WriteFile.restype = wintypes.BOOL
        self._k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self._k32.GetExitCodeProcess.restype = wintypes.BOOL
        self._k32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
        self._k32.TerminateProcess.restype = wintypes.BOOL
        self._k32.CreateProcessW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.LPWSTR,
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.BOOL,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.LPCWSTR,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        self._k32.CreateProcessW.restype = wintypes.BOOL
        self._hpc = wintypes.HANDLE()
        self._in_write = wintypes.HANDLE()
        self._out_read = wintypes.HANDLE()
        self._proc_handle = wintypes.HANDLE()
        self._thread_handle = wintypes.HANDLE()
        self._pid: int = 0
        self._closed = False
        self._reader: Optional[threading.Thread] = None

    @staticmethod
    def is_supported() -> bool:
        if sys.platform != "win32":
            return False
        try:
            k32 = ctypes.WinDLL("kernel32", use_last_error=False)
            return hasattr(k32, "CreatePseudoConsole")
        except Exception:
            return False

    def start(self) -> None:
        if not Path(self.executable).is_file():
            raise FileNotFoundError(f"Shell executable not found: {self.executable}")
        if not self.is_supported():
            raise RuntimeError("Windows ConPTY (CreatePseudoConsole) is not available.")

        class COORD(ctypes.Structure):
            _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

        class STARTUPINFOEXW(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("lpReserved", wintypes.LPWSTR),
                ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR),
                ("dwX", wintypes.DWORD),
                ("dwY", wintypes.DWORD),
                ("dwXSize", wintypes.DWORD),
                ("dwYSize", wintypes.DWORD),
                ("dwXCountChars", wintypes.DWORD),
                ("dwYCountChars", wintypes.DWORD),
                ("dwFillAttribute", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD),
                ("wShowWindow", wintypes.WORD),
                ("cbReserved2", wintypes.WORD),
                ("lpReserved2", ctypes.POINTER(wintypes.BYTE)),
                ("hStdInput", wintypes.HANDLE),
                ("hStdOutput", wintypes.HANDLE),
                ("hStdError", wintypes.HANDLE),
                ("lpAttributeList", ctypes.c_void_p),
            ]

        class PROCESS_INFORMATION(ctypes.Structure):
            _fields_ = [
                ("hProcess", wintypes.HANDLE),
                ("hThread", wintypes.HANDLE),
                ("dwProcessId", wintypes.DWORD),
                ("dwThreadId", wintypes.DWORD),
            ]

        in_read = wintypes.HANDLE()
        out_write = wintypes.HANDLE()
        if not self._k32.CreatePipe(ctypes.byref(in_read), ctypes.byref(self._in_write), None, 0):
            raise OSError(ctypes.get_last_error(), "CreatePipe (stdin) failed")
        if not self._k32.CreatePipe(ctypes.byref(self._out_read), ctypes.byref(out_write), None, 0):
            self._k32.CloseHandle(in_read)
            self._k32.CloseHandle(self._in_write)
            raise OSError(ctypes.get_last_error(), "CreatePipe (stdout) failed")

        self._k32.CreatePseudoConsole.argtypes = [COORD, wintypes.HANDLE, wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
        self._k32.CreatePseudoConsole.restype = ctypes.c_long
        hr = self._k32.CreatePseudoConsole(
            COORD(self.cols, self.rows),
            in_read,
            out_write,
            0,
            ctypes.byref(self._hpc),
        )
        # Close child-side pipe ends after CreatePseudoConsole duplicates them
        self._k32.CloseHandle(in_read)
        self._k32.CloseHandle(out_write)
        if hr != 0:
            raise OSError(hr, f"CreatePseudoConsole failed (HRESULT=0x{hr:08x})")

        attr_size = ctypes.c_size_t(0)
        self._k32.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(attr_size))
        attr_buf = (ctypes.c_byte * attr_size.value)()

        si_ex = STARTUPINFOEXW()
        si_ex.cb = ctypes.sizeof(STARTUPINFOEXW)
        si_ex.dwFlags = self.STARTF_USESTDHANDLES
        si_ex.lpAttributeList = ctypes.cast(attr_buf, ctypes.c_void_p)

        if not self._k32.InitializeProcThreadAttributeList(si_ex.lpAttributeList, 1, 0, ctypes.byref(attr_size)):
            raise OSError(ctypes.get_last_error(), "InitializeProcThreadAttributeList failed")

        try:
            self._k32.UpdateProcThreadAttribute.argtypes = [
                ctypes.c_void_p,
                wintypes.DWORD,
                ctypes.c_size_t,
                ctypes.c_void_p,
                ctypes.c_size_t,
                ctypes.c_void_p,
                ctypes.c_void_p,
            ]
            ok_attr = self._k32.UpdateProcThreadAttribute(
                si_ex.lpAttributeList,
                0,
                self.PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE,
                self._hpc,
                ctypes.sizeof(wintypes.HANDLE),
                None,
                None,
            )
            if not ok_attr:
                raise OSError(ctypes.get_last_error(), "UpdateProcThreadAttribute failed")

            cmd_line = subprocess.list2cmdline([self.executable, *self.args])
            pi = PROCESS_INFORMATION()
            ok_proc = self._k32.CreateProcessW(
                None,
                ctypes.create_unicode_buffer(cmd_line),
                None,
                None,
                False,
                self.EXTENDED_STARTUPINFO_PRESENT,
                None,
                ctypes.create_unicode_buffer(self.cwd),
                ctypes.byref(si_ex),
                ctypes.byref(pi),
            )
            if not ok_proc:
                raise OSError(ctypes.get_last_error(), f"CreateProcessW failed for {cmd_line}")

            self._proc_handle = pi.hProcess
            self._thread_handle = pi.hThread
            self._pid = int(pi.dwProcessId)
        finally:
            self._k32.DeleteProcThreadAttributeList(si_ex.lpAttributeList)

        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _read_loop(self) -> None:
        buf = ctypes.create_string_buffer(4096)
        read_bytes = wintypes.DWORD(0)
        pending = ""
        while not self._closed:
            ok = self._k32.ReadFile(self._out_read, buf, 4096, ctypes.byref(read_bytes), None)
            if not ok or read_bytes.value == 0:
                break
            chunk = buf.raw[: read_bytes.value].decode("utf-8", errors="replace")
            cleaned = clean_vt_output(chunk)
            if not cleaned:
                continue
            pending += cleaned
            if "\n" in pending:
                lines = pending.split("\n")
                pending = lines.pop()
                for ln in lines:
                    if self.on_output:
                        self.on_output(ln)
            elif len(pending) > 120 or pending.rstrip().endswith(("$", ">", "#", ":")):
                if self.on_output:
                    self.on_output(pending)
                pending = ""
        if pending and self.on_output:
            self.on_output(pending)

    def write(self, data: str) -> None:
        if self._closed or not self._in_write:
            return
        raw = data.encode("utf-8", errors="replace")
        written = wintypes.DWORD(0)
        self._k32.WriteFile(self._in_write, raw, len(raw), ctypes.byref(written), None)

    def send_command(self, command: str) -> None:
        self.write((command or "").rstrip("\r\n") + "\r")

    def interrupt(self) -> None:
        # Send ETX (Ctrl+C) through ConPTY stdin
        self.write("\x03")

    def resize(self, cols: int, rows: int) -> None:
        if self._closed or not self._hpc:
            return
        self.cols = max(40, int(cols))
        self.rows = max(10, int(rows))

        class COORD(ctypes.Structure):
            _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

        if hasattr(self._k32, "ResizePseudoConsole"):
            self._k32.ResizePseudoConsole.argtypes = [wintypes.HANDLE, COORD]
            self._k32.ResizePseudoConsole(self._hpc, COORD(self.cols, self.rows))

    def is_alive(self) -> bool:
        if not self._proc_handle:
            return False
        code = wintypes.DWORD(0)
        if not self._k32.GetExitCodeProcess(self._proc_handle, ctypes.byref(code)):
            return False
        return code.value == self.STILL_ACTIVE

    def exit_code(self) -> Optional[int]:
        if not self._proc_handle:
            return None
        code = wintypes.DWORD(0)
        if not self._k32.GetExitCodeProcess(self._proc_handle, ctypes.byref(code)):
            return None
        if code.value == self.STILL_ACTIVE:
            return None
        return int(code.value)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._hpc:
            try:
                self._k32.ClosePseudoConsole(self._hpc)
            except Exception:
                pass
            self._hpc = wintypes.HANDLE()
        if self._proc_handle and self.is_alive():
            try:
                self._k32.TerminateProcess(self._proc_handle, 0)
            except Exception:
                pass
        for h_attr in ("_in_write", "_out_read", "_thread_handle", "_proc_handle"):
            h = getattr(self, h_attr, None)
            if h:
                try:
                    self._k32.CloseHandle(h)
                except Exception:
                    pass
                setattr(self, h_attr, wintypes.HANDLE())
