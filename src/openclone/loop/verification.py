"""Real verification runner for Loop Engineering (no silent-pass behavior)."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from src.openclone.runtime.workforce import MAX_LOG_BYTES, redact


@dataclass
class VerificationResult:
    """Outcome of a concrete verification or regression run."""
    passed: bool
    exit_code: int
    summary: str
    output: str
    executed_count: int = 0
    passed_count: int = 0
    failed_count: int = 0
    duration_seconds: float = 0.0
    command: List[str] = field(default_factory=list)


class LoopVerifier:
    """Runs real test/check commands inside workspace; exceptions always fail verification."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()

    def _parse_pytest_counts(self, output: str, exit_code: int) -> tuple[int, int, int]:
        passed_m = re.search(r"(\d+)\s+passed", output)
        failed_m = re.search(r"(\d+)\s+failed", output)
        error_m = re.search(r"(\d+)\s+error", output)
        passed = int(passed_m.group(1)) if passed_m else 0
        failed = (int(failed_m.group(1)) if failed_m else 0) + (int(error_m.group(1)) if error_m else 0)
        executed = passed + failed
        if executed == 0 and exit_code == 0:
            return 0, 0, 0
        return executed, passed, failed

    def run_command(
        self,
        command: Optional[List[str]] = None,
        timeout: int = 120,
    ) -> VerificationResult:
        start = time.monotonic()
        cmd = list(command) if command else [sys.executable, "-m", "pytest", "-q", "--tb=short"]

        # Do not convert missing test suites or subprocess errors into synthetic passes
        if not command and not (self.workspace_root / "tests").is_dir():
            # Syntax verification fallback only on explicit Python files if no tests dir exists
            py_files = [
                p for p in self.workspace_root.rglob("*.py")
                if ".openclone" not in p.parts and ".aisdf" not in p.parts
            ]
            if not py_files:
                return VerificationResult(
                    passed=False,
                    exit_code=5,
                    summary="No tests/ directory or Python modules found to verify.",
                    output="Verification failed: zero tests and zero Python files found.",
                    duration_seconds=time.monotonic() - start,
                    command=cmd,
                )
            compile_cmd = [sys.executable, "-m", "py_compile"] + [str(p) for p in py_files[:100]]
            cmd = compile_cmd

        try:
            run_env = dict(os.environ)
            run_env["PYTHONDONTWRITEBYTECODE"] = "1"
            proc = subprocess.run(
                cmd,
                cwd=self.workspace_root,
                env=run_env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            duration = max(0.0, time.monotonic() - start)
            combined = redact(((proc.stdout or "") + "\n" + (proc.stderr or ""))[:MAX_LOG_BYTES]).strip()
            executed, passed_cnt, failed_cnt = self._parse_pytest_counts(combined, proc.returncode)
            if "py_compile" in " ".join(cmd) and proc.returncode == 0:
                executed = max(1, len(cmd) - 3)
                passed_cnt = executed
                failed_cnt = 0

            # Note: pytest exit code 5 means 0 tests collected -> not a valid verification pass
            ok = (proc.returncode == 0)
            summary = (
                f"Verification passed ({passed_cnt}/{executed} checks)."
                if ok
                else f"Verification failed (exit={proc.returncode}, failed={failed_cnt})."
            )
            return VerificationResult(
                passed=ok,
                exit_code=proc.returncode,
                summary=summary,
                output=combined,
                executed_count=executed,
                passed_count=passed_cnt,
                failed_count=failed_cnt,
                duration_seconds=duration,
                command=cmd,
            )
        except subprocess.TimeoutExpired as exc:
            return VerificationResult(
                passed=False,
                exit_code=124,
                summary=f"Verification timed out after {timeout}s.",
                output=redact(str(exc)),
                duration_seconds=max(0.0, time.monotonic() - start),
                command=cmd,
            )
        except Exception as exc:
            # Never swallow exceptions as success
            return VerificationResult(
                passed=False,
                exit_code=1,
                summary=f"Verification runner exception: {exc}",
                output=redact(str(exc)),
                duration_seconds=max(0.0, time.monotonic() - start),
                command=cmd,
            )
