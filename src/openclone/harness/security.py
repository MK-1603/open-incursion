"""Harness Engineering security boundaries, path confinement, and env sanitization."""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set

from src.openclone.core.errors import ErrorCode, OpenCloneHarnessError
from src.openclone.runtime.workforce import redact


class HarnessSecurityPolicy:
    """Enforces workspace confinement, command allowlists, env isolation, and secret redaction."""

    DANGEROUS_BINARIES: Set[str] = {
        "rm", "rmdir", "del", "erase", "format", "mkfs", "dd", "shutdown", "reboot",
        "chmod", "chown", "curl", "wget", "nc", "ncat", "ssh", "scp",
    }
    SHELL_METACHAR_RE = re.compile(r"[;&|`$><\n\r]")
    SECRET_ENV_RE = re.compile(r"(KEY|SECRET|TOKEN|PASSWORD|PASS|CREDENTIAL|AUTH|PRIVATE)", re.IGNORECASE)
    SAFE_BASE_ENV_KEYS: Set[str] = {
        "PATH", "PATHEXT", "SYSTEMROOT", "COMSPEC", "WINDIR", "TEMP", "TMP",
        "HOME", "USERPROFILE", "PYTHONPATH", "LANG", "LC_ALL", "TERM",
    }

    def __init__(
        self,
        workspace_root: Path,
        allowed_commands: Optional[Iterable[str]] = None,
        allow_network: bool = False,
        env_allowlist: Optional[Iterable[str]] = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.allowed_commands = set(allowed_commands) if allowed_commands is not None else {
            "python", "python3", "pytest", "npm", "npx", "node", "git", "py",
        }
        self.allow_network = allow_network
        self.env_allowlist = set(env_allowlist or [])

    def confine_path(self, target_path: str | Path) -> Path:
        """Ensure path stays strictly inside workspace_root."""
        raw = Path(target_path)
        resolved = raw.resolve() if raw.is_absolute() else (self.workspace_root / raw).resolve()
        if resolved != self.workspace_root and self.workspace_root not in resolved.parents:
            raise OpenCloneHarnessError(
                f"Path escapes harness workspace boundary: {target_path}",
                code=ErrorCode.ERR_HARNESS_ISOLATION.value,
                safe_message="Path boundary violation blocked by harness.",
            )
        return resolved

    def validate_command(self, argv: List[str], approved: bool = False) -> None:
        """Reject empty commands, shell injection tokens, and unauthorized binaries."""
        if not argv or not isinstance(argv, list):
            raise OpenCloneHarnessError("Command argv must be a non-empty list.", code=ErrorCode.ERR_HARNESS_POLICY.value)

        for token in argv:
            if not isinstance(token, str) or self.SHELL_METACHAR_RE.search(token):
                raise OpenCloneHarnessError(
                    f"Blocked shell metacharacter in command token: {redact(str(token))}",
                    code=ErrorCode.ERR_HARNESS_ISOLATION.value,
                )

        exe_name = Path(argv[0]).name.lower()
        if exe_name.endswith(".exe"):
            exe_name = exe_name[:-4]

        if exe_name in self.DANGEROUS_BINARIES and not approved:
            raise OpenCloneHarnessError(
                f"Blocked sensitive/destructive binary without human approval: {exe_name}",
                code=ErrorCode.ERR_HARNESS_POLICY.value,
            )

        # Allow explicit python executable paths cleanly (sys.executable)
        is_python_path = exe_name.startswith("python")
        if not is_python_path and self.allowed_commands and exe_name not in self.allowed_commands and not approved:
            raise OpenCloneHarnessError(
                f"Executable '{exe_name}' is outside harness command allowlist.",
                code=ErrorCode.ERR_HARNESS_POLICY.value,
            )

    def build_sanitized_env(self) -> Dict[str, str]:
        """Strip secret-bearing environment variables before subprocess execution."""
        sanitized: Dict[str, str] = {}
        for k, v in os.environ.items():
            if k in self.env_allowlist:
                sanitized[k] = v
                continue
            if self.SECRET_ENV_RE.search(k):
                continue
            if k.upper() in self.SAFE_BASE_ENV_KEYS:
                sanitized[k] = v

        if not self.allow_network:
            sanitized["OPENCLONE_NETWORK_POLICY"] = "DENY"
        else:
            sanitized["OPENCLONE_NETWORK_POLICY"] = "ALLOW"
        sanitized["OPENCLONE_SANDBOXED"] = "1"
        return sanitized

    @staticmethod
    def redact_text(text: str) -> str:
        return redact(text)
