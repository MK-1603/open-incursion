"""Safe Git subprocess runner with secret redaction and timeout enforcement."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import List

from src.openclone.git_agent.models import GitCommandResult

_SECRET_RE = re.compile(
    r"(https?://[^:\s]+:)([^@\s]+)(@)|"
    r"\b(sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,})\b|"
    r"(Bearer\s+)[A-Za-z0-9._-]{12,}",
    re.IGNORECASE,
)


def redact_git_output(text: str) -> str:
    def _sub(match: re.Match[str]) -> str:
        if match.group(1) and match.group(3):
            return f"{match.group(1)}[REDACTED]{match.group(3)}"
        if match.group(5):
            return f"{match.group(5)}[REDACTED]"
        return "[REDACTED]"

    return _SECRET_RE.sub(_sub, text)


class GitRunner:
    """Executes git CLI commands inside a bounded repository path."""

    def __init__(self, repo_path: Path, timeout_seconds: float = 30.0) -> None:
        self.repo_path = repo_path.resolve()
        self.timeout_seconds = timeout_seconds

    def run(self, args: List[str]) -> GitCommandResult:
        try:
            proc = subprocess.run(
                ["git", *args],
                cwd=str(self.repo_path),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
            )
            return GitCommandResult(
                args=args,
                exit_code=proc.returncode,
                stdout=redact_git_output(proc.stdout.rstrip()),
                stderr=redact_git_output(proc.stderr.rstrip()),
            )
        except subprocess.TimeoutExpired:
            return GitCommandResult(
                args=args,
                exit_code=124,
                stdout="",
                stderr=f"Git command timed out after {self.timeout_seconds}s",
            )
        except FileNotFoundError:
            return GitCommandResult(
                args=args,
                exit_code=127,
                stdout="",
                stderr="DEPENDENCY NOT AVAILABLE: 'git' executable not found on PATH.",
            )
