"""Unified OpenClone execution observability report and ledger bridge."""
from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.runtime.workforce import redact


@dataclass
class ExecutionReport:
    """Standardized observability payload for every harness/engineering operation."""
    execution_id: str = field(default_factory=lambda: f"exec-{uuid.uuid4().hex[:10]}")
    project_id: str = "LOCAL-PROJECT"
    task_id: str = "task-main"
    agent_id: str = "master-orchestrator"
    skill_id: Optional[str] = None
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    start_time: float = field(default_factory=time.time)
    completion_time: Optional[float] = None
    current_status: str = "RUNNING"
    changed_files: List[str] = field(default_factory=list)
    test_results: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    resource_consumption: Dict[str, Any] = field(default_factory=dict)
    approval_history: List[Dict[str, Any]] = field(default_factory=list)
    verification_evidence: Dict[str, Any] = field(default_factory=dict)

    def complete(self, status: str) -> None:
        self.current_status = status
        self.completion_time = time.time()

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_markdown(self) -> str:
        duration = (self.completion_time or time.time()) - self.start_time
        lines = [
            f"# Execution Report (`{self.execution_id}`)",
            f"- **Project:** `{self.project_id}` | **Task:** `{self.task_id}`",
            f"- **Agent:** `{self.agent_id}` | **Skill:** `{self.skill_id or 'none'}`",
            f"- **Status:** `{self.current_status}` | **Duration:** `{duration:.3f}s`",
            f"- **Tool Calls:** {len(self.tool_calls)} | **Changed Files:** {len(self.changed_files)}",
        ]
        if self.errors:
            lines.append("- **Errors:**")
            for err in self.errors:
                lines.append(f"  - `{redact(err)}`")
        return "\n".join(lines)


class HarnessObserver:
    """Logs harness lifecycle events cleanly into existing runtime Ledger + telemetry directory."""

    def __init__(self, workspace_root: Path, ledger: Any = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.ledger = ledger
        self.telemetry_dir = self.workspace_root / ".openclone" / "telemetry"

    def record(self, report: ExecutionReport, event_type: str, payload: Optional[Dict[str, Any]] = None) -> None:
        if self.ledger is not None:
            try:
                self.ledger.event(
                    report.task_id,
                    event_type,
                    report.agent_id,
                    {"execution_id": report.execution_id, **(payload or {})},
                )
            except Exception as exc:
                logging.getLogger("openclone.harness.observability").warning(
                    "Failed to record ledger event %s for %s: %s", event_type, report.task_id, exc
                )

    def persist_report(self, report: ExecutionReport) -> Path:
        self.telemetry_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.telemetry_dir / f"{report.execution_id}.json"
        out_path.write_text(redact(json.dumps(report.to_dict(), indent=2, default=str)), encoding="utf-8")
        return out_path
