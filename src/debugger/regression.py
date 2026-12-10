"""Regression Verification Engine.

Executes test suites safely via subprocess (shell=False), validates that
reported defects are resolved post-fix, checks approval-gate compliance for
patch proposals, and generates structured verification reports.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class TestExecutionResult:
    """Result of running an automated test command."""

    command: List[str]
    passed: bool
    return_code: int
    total_tests: int = 0
    passed_tests: int = 0
    failed_tests: int = 0
    skipped_tests: int = 0
    duration_seconds: float = 0.0
    stdout: str = ""
    stderr: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class VerificationReport:
    """Verification report confirming fix effectiveness and regression safety."""

    verification_id: str
    incident_id: str
    status: str  # VERIFIED | FAILED | PARTIAL | NOT_RUN
    summary: str
    test_result: Optional[TestExecutionResult] = None
    regression_checks: List[Dict[str, Any]] = field(default_factory=list)
    approval_gates_respected: bool = True
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        if self.test_result is not None:
            data["test_result"] = self.test_result.to_dict()
        return data

    def to_markdown(self) -> str:
        lines = [
            f"# Verification Report ({self.verification_id})",
            f"- **Incident ID**: `{self.incident_id}`",
            f"- **Status**: `{self.status}`",
            f"- **Approval Gates Respected**: `{self.approval_gates_respected}`",
            f"- **Timestamp**: `{self.timestamp}`",
            f"- **Summary**: {self.summary}",
        ]
        if self.test_result is not None:
            tr = self.test_result
            lines.extend([
                "",
                "## Test Execution",
                f"- **Command**: `{' '.join(tr.command)}`",
                f"- **Return Code**: `{tr.return_code}`",
                f"- **Passed / Failed / Skipped / Total**: `{tr.passed_tests} / {tr.failed_tests} / {tr.skipped_tests} / {tr.total_tests}`",
                f"- **Duration**: `{tr.duration_seconds:.3f}s`",
            ])
        if self.regression_checks:
            lines.extend(["", "## Regression Checks"])
            for chk in self.regression_checks:
                lines.append(f"- **{chk.get('check', 'check')}**: `{chk.get('status', 'UNKNOWN')}` — {chk.get('detail', '')}")
        return "\n".join(lines)


class RegressionVerificationEngine:
    """Runs verification tests and enforces truthful post-fix verification."""

    def _parse_pytest_counts(self, output: str) -> tuple[int, int, int]:
        passed = failed = skipped = 0
        m_pass = re.search(r"(\d+)\s+passed", output)
        m_fail = re.search(r"(\d+)\s+(?:failed|error)", output)
        m_skip = re.search(r"(\d+)\s+skipped", output)
        if m_pass:
            passed = int(m_pass.group(1))
        if m_fail:
            failed = int(m_fail.group(1))
        if m_skip:
            skipped = int(m_skip.group(1))
        return passed, failed, skipped

    def run_tests(
        self,
        test_target: Optional[str | Path] = None,
        workspace_root: Optional[Path] = None,
        timeout: int = 60,
        extra_args: Optional[List[str]] = None,
    ) -> TestExecutionResult:
        """Execute pytest in a subprocess with shell=False and parse exact counts."""
        cmd = [sys.executable, "-m", "pytest"]
        if test_target is not None:
            cmd.append(str(test_target))
        if extra_args:
            cmd.extend(extra_args)
        else:
            cmd.append("-q")

        cwd = str(workspace_root.resolve()) if workspace_root is not None else None
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False,
            )
            duration = time.perf_counter() - t0
            combined = f"{proc.stdout}\n{proc.stderr}"
            passed_n, failed_n, skipped_n = self._parse_pytest_counts(combined)
            total_n = passed_n + failed_n + skipped_n
            ok = proc.returncode == 0 and failed_n == 0 and passed_n > 0
            return TestExecutionResult(
                command=cmd,
                passed=ok,
                return_code=proc.returncode,
                total_tests=total_n,
                passed_tests=passed_n,
                failed_tests=failed_n,
                skipped_tests=skipped_n,
                duration_seconds=round(duration, 3),
                stdout=proc.stdout,
                stderr=proc.stderr,
            )
        except subprocess.TimeoutExpired as exc:
            duration = time.perf_counter() - t0
            return TestExecutionResult(
                command=cmd,
                passed=False,
                return_code=-1,
                duration_seconds=round(duration, 3),
                stdout=str(exc.stdout or ""),
                stderr=f"Test execution timed out after {timeout}s.",
            )

    def verify_fix(
        self,
        incident_id: str,
        pre_fix_problems: Optional[List[Dict[str, Any]]] = None,
        post_fix_diagnostic: Optional[Dict[str, Any]] = None,
        test_result: Optional[TestExecutionResult] = None,
        patch_proposals: Optional[List[Dict[str, Any]]] = None,
    ) -> VerificationReport:
        """Verify fix resolution, test execution pass, and approval gate compliance."""
        checks: List[Dict[str, Any]] = []
        approval_ok = True

        for prop in patch_proposals or []:
            if prop.get("requires_approval") and prop.get("applied") and not prop.get("approved"):
                approval_ok = False
        checks.append({
            "check": "approval_gate_compliance",
            "status": "PASSED" if approval_ok else "FAILED",
            "detail": "All risky/production patches respected approval gates." if approval_ok else "Unapproved risky patch was applied.",
        })

        pre_count = len(pre_fix_problems or [])
        post_count = 0
        if post_fix_diagnostic is not None:
            post_problems = post_fix_diagnostic.get("problems_detected", [])
            post_count = len(post_problems)
            resolved = post_count == 0 or post_count < pre_count
            checks.append({
                "check": "post_fix_diagnostic",
                "status": "PASSED" if resolved else "FAILED",
                "detail": f"Pre-fix issues: {pre_count}, post-fix issues: {post_count}.",
            })

        if test_result is None:
            checks.append({
                "check": "test_execution",
                "status": "NOT_RUN",
                "detail": "No test execution result provided; cannot mark VERIFIED.",
            })
            return VerificationReport(
                verification_id=f"ver-{uuid.uuid4().hex[:8]}",
                incident_id=incident_id,
                status="NOT_RUN" if approval_ok else "FAILED",
                summary="Verification incomplete: automated tests have not been executed.",
                test_result=None,
                regression_checks=checks,
                approval_gates_respected=approval_ok,
            )

        checks.append({
            "check": "test_execution",
            "status": "PASSED" if test_result.passed else "FAILED",
            "detail": f"{test_result.passed_tests} passed, {test_result.failed_tests} failed, {test_result.skipped_tests} skipped.",
        })

        all_checks_passed = approval_ok and test_result.passed and all(
            c["status"] == "PASSED" for c in checks
        )
        status = "VERIFIED" if all_checks_passed else "FAILED"
        summary = (
            f"Fix verified: {test_result.passed_tests} test(s) passed with 0 failures."
            if status == "VERIFIED"
            else f"Verification failed: tests_passed={test_result.passed}, approval_ok={approval_ok}."
        )
        return VerificationReport(
            verification_id=f"ver-{uuid.uuid4().hex[:8]}",
            incident_id=incident_id,
            status=status,
            summary=summary,
            test_result=test_result,
            regression_checks=checks,
            approval_gates_respected=approval_ok,
        )

    def generate_report(self, verification: VerificationReport) -> str:
        """Render a VerificationReport as Markdown."""
        return verification.to_markdown()
