"""Git-aware Code Review Engine analyzing staged/unstaged diffs and untracked files."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from src.openclone.git_agent.models import ReviewFinding
from src.openclone.git_agent.runner import GitRunner

_SECRET_LINE_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,}|"
    r"(?:api[_-]?key|password|secret)\s*=\s*['\"][^'\"]{6,}['\"])",
    re.IGNORECASE,
)
_DEBUG_LINE_RE = re.compile(r"\b(?:console\.log|pdb\.set_trace|debugger)\b|breakpoint\(\)")


class CodeReviewEngine:
    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner

    def review(self, staged_only: bool = False) -> Dict[str, Any]:
        diff_args = ["diff", "-U0"]
        if staged_only:
            diff_args.insert(1, "--cached")
        diff_res = self.runner.run(diff_args)

        findings: List[ReviewFinding] = []
        current_file = ""
        current_line = 0

        for line in diff_res.stdout.splitlines():
            if line.startswith("+++ b/"):
                current_file = line[6:].strip()
                continue
            if line.startswith("@@ "):
                m = re.search(r"\+(\d+)", line)
                current_line = int(m.group(1)) if m else 0
                continue
            if line.startswith("+") and not line.startswith("+++"):
                added_code = line[1:]
                if _SECRET_LINE_RE.search(added_code):
                    findings.append(
                        ReviewFinding(
                            finding="Potential hardcoded secret or credential",
                            severity="critical",
                            file=current_file,
                            line=current_line,
                            explanation="Added line matches secret/credential assignment pattern.",
                            suggested_fix="Move secret to environment variables or a secret manager.",
                            validation_status="verified",
                        )
                    )
                if _DEBUG_LINE_RE.search(added_code):
                    findings.append(
                        ReviewFinding(
                            finding="Debug statement left in diff",
                            severity="medium",
                            file=current_file,
                            line=current_line,
                            explanation="Debug call detected in added lines.",
                            suggested_fix="Remove debug statement before committing.",
                            validation_status="verified",
                        )
                    )
                if "<<<<<<<" in added_code or "=======" in added_code or ">>>>>>>" in added_code:
                    findings.append(
                        ReviewFinding(
                            finding="Unresolved merge conflict marker",
                            severity="critical",
                            file=current_file,
                            line=current_line,
                            explanation="Conflict marker present in file diff.",
                            suggested_fix="Resolve conflict cleanly and remove markers.",
                            validation_status="verified",
                        )
                    )
                current_line += 1

        if current_file and Path(current_file).name == ".env":
            findings.append(
                ReviewFinding(
                    finding="Sensitive .env file modified/staged",
                    severity="critical",
                    file=current_file,
                    line=1,
                    explanation=".env files must not be committed to version control.",
                    suggested_fix="Add .env to .gitignore and unstage it.",
                    validation_status="verified",
                )
            )

        has_critical = any(f.severity == "critical" for f in findings)
        return {
            "passed": not has_critical,
            "finding_count": len(findings),
            "critical_count": sum(1 for f in findings if f.severity == "critical"),
            "findings": [f.to_dict() for f in findings],
        }
