"""System shell detection and user preference persistence for OpenClone Desktop Terminal."""
from __future__ import annotations

import json
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from src.openclone.core.runtime_paths import get_user_config_dir


@dataclass(frozen=True)
class ShellInfo:
    shell_id: str
    display_name: str
    executable: str
    args: List[str]
    available: bool
    source: str
    error: str = ""


def _find_git_bash() -> Optional[Tuple[str, str]]:
    """Locate real Git for Windows bash.exe (never System32 WSL bash.exe)."""
    if sys.platform != "win32":
        bash_path = shutil.which("bash")
        return (bash_path, "PATH") if bash_path else None

    try:
        import winreg

        reg_paths = [
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\GitForWindows"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\GitForWindows"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\GitForWindows"),
        ]
        for hive, subkey in reg_paths:
            try:
                with winreg.OpenKey(hive, subkey) as key:
                    inst, _ = winreg.QueryValueEx(key, "InstallPath")
                    for rel in ("bin\\bash.exe", "usr\\bin\\bash.exe"):
                        cand = Path(str(inst)) / rel
                        if cand.is_file():
                            return str(cand), "windows-registry"
            except OSError:
                continue
    except Exception:
        pass

    git_exe = shutil.which("git")
    if git_exe:
        git_root = Path(git_exe).resolve().parent.parent
        for rel in ("bin\\bash.exe", "usr\\bin\\bash.exe"):
            cand = git_root / rel
            if cand.is_file():
                return str(cand), "git-path"

    candidates = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe",
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Git" / "bin" / "bash.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Git" / "bin" / "bash.exe",
    ]
    for cand in candidates:
        if cand.is_file():
            return str(cand), "standard-path"

    bash_which = shutil.which("bash")
    if bash_which and "system32" not in bash_which.lower():
        return bash_which, "PATH"
    return None


def detect_installed_shells() -> Dict[str, ShellInfo]:
    """Detect installed system shells (Git Bash, Windows PowerShell, PowerShell 7, CMD)."""
    shells: Dict[str, ShellInfo] = {}

    git_bash = _find_git_bash()
    if git_bash:
        exe, src = git_bash
        shells["git-bash"] = ShellInfo(
            shell_id="git-bash",
            display_name="Git Bash",
            executable=exe,
            args=["--login", "-i"],
            available=True,
            source=src,
        )
    else:
        shells["git-bash"] = ShellInfo(
            shell_id="git-bash",
            display_name="Git Bash",
            executable="",
            args=["--login", "-i"],
            available=False,
            source="not-found",
            error="Git Bash (bash.exe) is not installed.",
        )

    ps_exe = shutil.which("powershell.exe") or shutil.which("powershell")
    if not ps_exe and sys.platform == "win32":
        win_ps = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        if win_ps.is_file():
            ps_exe = str(win_ps)
    shells["powershell"] = ShellInfo(
        shell_id="powershell",
        display_name="Windows PowerShell",
        executable=ps_exe or "",
        args=["-NoLogo"],
        available=bool(ps_exe),
        source="system" if ps_exe else "not-found",
        error="" if ps_exe else "powershell.exe is not installed.",
    )

    pwsh_exe = shutil.which("pwsh.exe") or shutil.which("pwsh")
    shells["pwsh"] = ShellInfo(
        shell_id="pwsh",
        display_name="PowerShell 7",
        executable=pwsh_exe or "",
        args=["-NoLogo"],
        available=bool(pwsh_exe),
        source="PATH" if pwsh_exe else "not-found",
        error="" if pwsh_exe else "PowerShell 7 (pwsh.exe) is not installed.",
    )

    cmd_exe = shutil.which("cmd.exe") or (
        str(Path(os.environ.get("COMSPEC", r"C:\Windows\System32\cmd.exe")))
        if sys.platform == "win32"
        else None
    )
    if cmd_exe and not Path(cmd_exe).is_file():
        cmd_exe = None
    shells["cmd"] = ShellInfo(
        shell_id="cmd",
        display_name="Command Prompt",
        executable=cmd_exe or "",
        args=[],
        available=bool(cmd_exe),
        source="system" if cmd_exe else "not-found",
        error="" if cmd_exe else "cmd.exe is not available.",
    )
    return shells


def _settings_path() -> Path:
    return get_user_config_dir() / "config" / "desktop_settings.json"


def get_preferred_shell() -> str:
    """Return user's preferred default shell, falling back to first available."""
    shells = detect_installed_shells()
    p = _settings_path()
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            pref = str(data.get("default_shell", "")).strip()
            if pref in shells and shells[pref].available:
                return pref
            if pref == "openclone":
                return "openclone"
        except Exception:
            pass
    for cand in ("git-bash", "powershell", "pwsh", "cmd"):
        if cand in shells and shells[cand].available:
            return cand
    return "openclone"


def set_preferred_shell(shell_id: str) -> Dict[str, str]:
    """Persist preferred default shell in user config directory atomically."""
    sid = (shell_id or "").strip().lower()
    shells = detect_installed_shells()
    if sid != "openclone":
        if sid not in shells:
            raise ValueError(f"Unknown shell '{shell_id}'.")
        if not shells[sid].available:
            raise RuntimeError(shells[sid].error or f"Shell '{sid}' is not installed.")
    p = _settings_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    payload: Dict[str, str] = {}
    if p.is_file():
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            payload = {}
    payload["default_shell"] = sid
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(p)
    return payload
