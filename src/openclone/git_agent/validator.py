"""Pre-Commit Validation Engine supporting configurable profiles and detected project tools."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from src.openclone.git_agent.changes import ChangeIntelligence
from src.openclone.git_agent.models import ValidationCheckResult, ValidationProfile
from src.openclone.git_agent.reviewer import CodeReviewEngine
from src.openclone.git_agent.runner import GitRunner


class PreCommitValidationEngine:
    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner
        self.repo_root = runner.repo_path

    def validate(self, profile: ValidationProfile = ValidationProfile.STANDARD, staged_only: bool = False) -> Dict[str, Any]:
        checks: List[ValidationCheckResult] = []

        # 1. Diff & Sensitive File Check
        changes = ChangeIntelligence(self.runner).analyze(staged_only=staged_only)
        if changes["sensitive_files"]:
            checks.append(
                ValidationCheckResult(
                    name="sensitive_file_guard",
                    status="failed",
                    output=f"Sensitive files detected: {', '.join(changes['sensitive_files'])}",
                )
            )
        else:
            checks.append(ValidationCheckResult(name="sensitive_file_guard", status="passed", output="No sensitive files in diff."))

        # 2. Code Review & Secret Diff Scan
        review = CodeReviewEngine(self.runner).review(staged_only=staged_only)
        if review["critical_count"] > 0:
            checks.append(
                ValidationCheckResult(
                    name="code_review_diff_scan",
                    status="failed",
                    output=f"{review['critical_count']} critical review finding(s).",
                )
            )
        else:
            checks.append(
                ValidationCheckResult(
                    name="code_review_diff_scan",
                    status="passed",
                    output=f"0 critical findings ({review['finding_count']} total).",
                )
            )

        # 3. Repo Secret Scanner (if present in repo)
        scanner = self.repo_root / "tools" / "scan_secrets.py"
        if profile in (ValidationProfile.STANDARD, ValidationProfile.FULL, ValidationProfile.SECURITY, ValidationProfile.RELEASE) and scanner.exists():
            proc = subprocess.run(
                [sys.executable, str(scanner), "--mode", "tracked"],
                cwd=str(self.repo_root),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=180,
            )
            checks.append(
                ValidationCheckResult(
                    name="secret_scanning",
                    status="passed" if proc.returncode == 0 else "failed",
                    output=(proc.stdout or proc.stderr).strip(),
                )
            )

        # 4. Repo / Build Validation (for full/release profiles if present)
        validator = self.repo_root / "tools" / "validate_repository.py"
        if profile in (ValidationProfile.FULL, ValidationProfile.RELEASE) and validator.exists():
            proc = subprocess.run(
                [sys.executable, str(validator)],
                cwd=str(self.repo_root),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=90,
            )
            checks.append(
                ValidationCheckResult(
                    name="repository_validation",
                    status="passed" if proc.returncode == 0 else "failed",
                    output=(proc.stdout or proc.stderr).strip(),
                )
            )

        failed = [c for c in checks if c.status == "failed"]
        return {
            "profile": profile.value,
            "passed": len(failed) == 0,
            "failed_count": len(failed),
            "checks": [c.to_dict() for c in checks],
        }
