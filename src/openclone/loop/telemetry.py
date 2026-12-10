"""Telemetry and execution summary formatting for Loop Engineering."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from src.openclone.loop.retry_policy import LoopStage, TerminalState


@dataclass
class LoopExecutionReport:
    """Observable execution summary emitted by LoopController / LoopEngine."""
    execution_id: str
    task_id: str
    final_status: TerminalState
    current_stage: LoopStage
    attempts: int
    previous_failures: List[Dict[str, Any]] = field(default_factory=list)
    applied_changes: List[Dict[str, Any]] = field(default_factory=list)
    verification_results: List[Dict[str, Any]] = field(default_factory=list)
    resource_consumption: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

    @property
    def succeeded(self) -> bool:
        return self.final_status == TerminalState.SUCCESS

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["final_status"] = self.final_status.value
        payload["current_stage"] = self.current_stage.value
        return payload


class LoopTelemetry:
    """Builds observable telemetry payloads from loop state and budget snapshots."""

    @staticmethod
    def build_report(
        state_dict: Dict[str, Any],
        budget_dict: Dict[str, Any],
        final_status: TerminalState,
        error_message: Optional[str] = None,
    ) -> LoopExecutionReport:
        return LoopExecutionReport(
            execution_id=state_dict["execution_id"],
            task_id=state_dict["task_id"],
            final_status=final_status,
            current_stage=LoopStage(state_dict["current_stage"]),
            attempts=state_dict.get("attempt", 0),
            previous_failures=state_dict.get("previous_failures", []),
            applied_changes=state_dict.get("applied_changes", []),
            verification_results=state_dict.get("verification_results", []),
            resource_consumption=budget_dict,
            error_message=error_message,
        )
