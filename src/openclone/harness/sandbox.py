"""Harness Engineering isolated subprocess sandbox executor."""
from __future__ import annotations

import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from src.openclone.core.errors import ErrorCode, OpenCloneHarnessError
from src.openclone.harness.security import HarnessSecurityPolicy
from src.openclone.runtime.workforce import MAX_LOG_BYTES


@dataclass
class SandboxResult:
    """Captured sandbox execution outcome with truthful isolation classification."""
    success: bool
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float
    isolation_mode: str
    command: List[str] = field(default_factory=list)


class SandboxExecutor:
    """Executes tool and verification commands in a confined non-shell environment."""

    DANGEROUS_ENV_KEYS = {
        "LD_PRELOAD", "LD_LIBRARY_PATH", "DYLD_INSERT_LIBRARIES",
        "PYTHONPATH", "PYTHONSTARTUP", "NODE_OPTIONS", "BASH_ENV",
    }

    def __init__(
        self,
        policy: HarnessSecurityPolicy,
        prefer_container: bool = False,
        container_image: str = "python:3.12-slim",
    ):
        if container_image.startswith("-"):
            raise ValueError("Invalid container_image: cannot start with '-'.")
        self.policy = policy
        self.prefer_container = prefer_container
        self.container_image = container_image

    @staticmethod
    def get_container_binary() -> Optional[str]:
        """Return 'docker' or 'podman' if available on PATH, else None."""
        for candidate in ("docker", "podman"):
            if shutil.which(candidate) is not None:
                return candidate
        return None

    @staticmethod
    def probe_container_runtime() -> bool:
        """Truthfully report whether Docker/Podman CLI is available on PATH."""
        return SandboxExecutor.get_container_binary() is not None

    def get_isolation_mode(self) -> str:
        # Honest classification: only report CONTAINER_ISOLATED when container mode is active and available
        if self.prefer_container and self.probe_container_runtime():
            return "CONTAINER_ISOLATED"
        return "OS_SUBPROCESS_CONFINED"

    def build_container_argv(self, argv: List[str], confined_cwd: Path, runtime_bin: str = "docker") -> List[str]:
        """Construct non-shell container invocation with workspace mount and network policy."""
        net_flag = "bridge" if self.policy.allow_network else "none"
        return [
            runtime_bin,
            "run",
            "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            f"--network={net_flag}",
            "-v",
            f"{confined_cwd}:/workspace",
            "-w",
            "/workspace",
            self.container_image,
            *argv,
        ]

    def run(
        self,
        argv: List[str],
        cwd: Optional[str | Path] = None,
        timeout: int = 120,
        approved: bool = False,
        extra_env: Optional[Dict[str, str]] = None,
    ) -> SandboxResult:
        if timeout <= 0:
            raise OpenCloneHarnessError("Sandbox timeout must be > 0.", code=ErrorCode.ERR_HARNESS_POLICY.value)
        self.policy.validate_command(argv, approved=approved)
        confined_cwd = self.policy.confine_path(cwd) if cwd is not None else self.policy.workspace_root
        env = self.policy.build_sanitized_env()
        if extra_env:
            for k, v in extra_env.items():
                if k.upper() in self.DANGEROUS_ENV_KEYS:
                    continue
                if not self.policy.SECRET_ENV_RE.search(k):
                    env[k] = v

        exec_argv = list(argv)
        container_bin = self.get_container_binary() if self.prefer_container else None
        if container_bin is not None:
            exec_argv = self.build_container_argv(exec_argv, confined_cwd, runtime_bin=container_bin)

        start = time.monotonic()
        try:
            proc = subprocess.run(
                exec_argv,
                cwd=confined_cwd,
                env=env,
                shell=False,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return SandboxResult(
                success=(proc.returncode == 0),
                exit_code=proc.returncode,
                stdout=self.policy.redact_text(proc.stdout or "")[:MAX_LOG_BYTES],
                stderr=self.policy.redact_text(proc.stderr or "")[:MAX_LOG_BYTES],
                duration_seconds=max(0.0, time.monotonic() - start),
                isolation_mode=self.get_isolation_mode(),
                command=list(argv),
            )
        except subprocess.TimeoutExpired as exc:
            raise OpenCloneHarnessError(
                f"Sandbox command timed out after {timeout}s: {' '.join(argv)}",
                code=ErrorCode.ERR_LOOP_TIMEOUT.value,
                cause=exc,
            ) from exc
        except OpenCloneHarnessError:
            raise
        except Exception as exc:
            raise OpenCloneHarnessError(
                f"Sandbox execution failed: {exc}",
                code=ErrorCode.ERR_HARNESS_ISOLATION.value,
                cause=exc,
            ) from exc
