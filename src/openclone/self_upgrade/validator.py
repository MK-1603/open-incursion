"""Upgrade Validator: runs verification checks and compares before/after results."""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.loop.verification import LoopVerifier


@dataclass
class UpgradeValidationResult:
    passed: bool
    summary: str
    checks: List[Dict[str, Any]] = field(default_factory=list)


class UpgradeValidator:
    """Validates an applied upgrade using real test/syntax/security checks."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()
        self.verifier = LoopVerifier(self.workspace_root)

    def validate(
        self,
        commands: Optional[List[List[str]]] = None,
        before_passed: Optional[int] = None,
    ) -> UpgradeValidationResult:
        cmds = commands or [[sys.executable, "-m", "pytest", "-q", "--tb=short"]]
        checks: List[Dict[str, Any]] = []
        all_ok = True

        for cmd in cmds:
            res = self.verifier.run_command(cmd)
            checks.append({
                "command": cmd,
                "passed": res.passed,
                "exit_code": res.exit_code,
                "executed_count": res.executed_count,
                "passed_count": res.passed_count,
                "summary": res.summary,
            })
            if not res.passed:
                all_ok = False
            if before_passed is not None and res.passed_count < before_passed:
                all_ok = False

        summary = "All upgrade validation checks passed." if all_ok else "Upgrade validation failed."
        return UpgradeValidationResult(passed=all_ok, summary=summary, checks=checks)
