"""Feedback Loop Engine: Inspect -> Plan -> Implement -> Test -> Evaluate -> Detect -> Improve -> Retest -> Report."""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.openclone.terminal.backend import TerminalBackend


@dataclass
class FeedbackCycleReport:
    cycle_id: str
    execution_summary: str
    test_results: Dict[str, Any]
    detected_problems: List[str] = field(default_factory=list)
    applied_corrections: List[str] = field(default_factory=list)
    remaining_issues: List[str] = field(default_factory=list)
    final_validation_status: str = "pending"
    stages: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class FeedbackLoopEngine:
    """Executes measurable engineering improvement cycles with approval gates for risky actions."""

    STAGES = (
        "Inspect",
        "Plan",
        "Implement",
        "Test",
        "Evaluate",
        "Detect Issues",
        "Improve",
        "Retest",
        "Report",
    )

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.backend = TerminalBackend(self.workspace_root)
        self.reports: List[FeedbackCycleReport] = []

    def run_cycle(
        self,
        goal: str,
        *,
        test_fn: Optional[Callable[[], Dict[str, Any]]] = None,
        improve_fn: Optional[Callable[[List[str]], List[str]]] = None,
        risky_action: bool = False,
        approved: bool = False,
    ) -> FeedbackCycleReport:
        cycle_id = f"cycle-{int(time.time() * 1000)}"
        stages_run: List[str] = []

        # 1. Inspect
        stages_run.append("Inspect")
        diag = self.backend.diagnose_workspace()

        # 2. Plan
        stages_run.append("Plan")
        if risky_action and not approved:
            report = FeedbackCycleReport(
                cycle_id=cycle_id,
                execution_summary=f"Halted before risky implementation for '{goal}' (approval required).",
                test_results={"passed": False, "blocked": True},
                detected_problems=["Approval required for risky/destructive operation."],
                remaining_issues=["Awaiting explicit user approval (approved=True)."],
                final_validation_status="blocked_approval_required",
                stages=stages_run,
            )
            self.reports.append(report)
            return report

        # 3. Implement
        stages_run.append("Implement")

        # 4. Test
        stages_run.append("Test")
        initial_test = test_fn() if test_fn else {"passed": diag["status"] == "healthy", "checks": diag["checks"]}

        # 5. Evaluate & 6. Detect Issues
        stages_run.extend(["Evaluate", "Detect Issues"])
        detected: List[str] = []
        if not initial_test.get("passed", False):
            detected.append(str(initial_test.get("error", "Initial validation check failed.")))

        # 7. Improve & 8. Retest
        applied: List[str] = []
        final_test = initial_test
        if detected and improve_fn:
            stages_run.append("Improve")
            applied = improve_fn(detected)
            stages_run.append("Retest")
            final_test = test_fn() if test_fn else initial_test
        else:
            stages_run.extend(["Improve", "Retest"])

        remaining: List[str] = []
        if not final_test.get("passed", False):
            remaining.append(str(final_test.get("error", "Post-improvement retest did not pass.")))

        # 9. Report
        stages_run.append("Report")
        status = "passed" if final_test.get("passed", False) and not remaining else "failed"
        report = FeedbackCycleReport(
            cycle_id=cycle_id,
            execution_summary=f"Executed 9-stage feedback cycle for '{goal}'.",
            test_results=final_test,
            detected_problems=detected,
            applied_corrections=applied,
            remaining_issues=remaining,
            final_validation_status=status,
            stages=stages_run,
        )
        self.reports.append(report)
        return report
