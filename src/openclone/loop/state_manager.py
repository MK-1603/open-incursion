"""Durable loop execution state tracking and checkpoint persistence."""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.loop.retry_policy import LoopStage, TerminalState


@dataclass
class LoopStateSnapshot:
    """Observable snapshot of a loop execution lifecycle."""
    execution_id: str = field(default_factory=lambda: f"loop-{uuid.uuid4().hex[:10]}")
    task_id: str = "task-loop"
    current_stage: LoopStage = LoopStage.PLAN
    attempt: int = 0
    previous_failures: List[Dict[str, Any]] = field(default_factory=list)
    applied_changes: List[Dict[str, Any]] = field(default_factory=list)
    verification_results: List[Dict[str, Any]] = field(default_factory=list)
    final_status: Optional[TerminalState] = None
    started_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None
    cancelled: bool = False

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["current_stage"] = self.current_stage.value
        data["final_status"] = self.final_status.value if self.final_status else None
        return data


class LoopStateManager:
    """Persists loop state transitions to disk and forwards optional ledger events."""

    def __init__(self, workspace_root: Path, task_id: str = "task-loop", ledger: Any = None):
        self.workspace_root = Path(workspace_root).resolve()
        self.ledger = ledger
        self.state = LoopStateSnapshot(task_id=task_id)
        self.state_dir = self.workspace_root / ".openclone" / "loop_state"

    def transition(self, stage: LoopStage, detail: Optional[Dict[str, Any]] = None) -> None:
        self.state.current_stage = stage
        self._emit(f"LOOP_STAGE_{stage.value}", detail or {"stage": stage.value})
        self.save_checkpoint()

    def record_failure(self, failure: Dict[str, Any]) -> None:
        self.state.previous_failures.append(failure)
        self._emit("LOOP_FAILURE_RECORDED", failure)
        self.save_checkpoint()

    def record_change(self, change: Dict[str, Any]) -> None:
        self.state.applied_changes.append(change)
        self._emit("LOOP_CHANGE_APPLIED", change)
        self.save_checkpoint()

    def record_verification(self, verification: Dict[str, Any]) -> None:
        self.state.verification_results.append(verification)
        self._emit("LOOP_VERIFICATION_RESULT", verification)
        self.save_checkpoint()

    def finalize(self, status: TerminalState) -> None:
        self.state.final_status = status
        self.state.completed_at = time.time()
        self.state.current_stage = LoopStage.COMPLETE
        self._emit("LOOP_COMPLETED", {"status": status.value, "execution_id": self.state.execution_id})
        self.save_checkpoint()

    def cancel(self, reason: str = "Cancelled by operator") -> None:
        self.state.cancelled = True
        self.state.final_status = TerminalState.CANCELLED
        self.state.completed_at = time.time()
        self._emit("LOOP_CANCELLED", {"reason": reason})
        self.save_checkpoint()

    def save_checkpoint(self) -> Path:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        cp_path = self.state_dir / f"{self.state.execution_id}.json"
        cp_path.write_text(json.dumps(self.state.to_dict(), indent=2), encoding="utf-8")
        return cp_path

    def load_checkpoint(self, execution_id: str) -> Optional[LoopStateSnapshot]:
        cp_path = self.state_dir / f"{execution_id}.json"
        if not cp_path.exists():
            return None
        raw = json.loads(cp_path.read_text(encoding="utf-8"))
        snap = LoopStateSnapshot(
            execution_id=raw["execution_id"],
            task_id=raw["task_id"],
            current_stage=LoopStage(raw["current_stage"]),
            attempt=raw.get("attempt", 0),
            previous_failures=raw.get("previous_failures", []),
            applied_changes=raw.get("applied_changes", []),
            verification_results=raw.get("verification_results", []),
            final_status=TerminalState(raw["final_status"]) if raw.get("final_status") else None,
            started_at=raw.get("started_at", time.time()),
            completed_at=raw.get("completed_at"),
            cancelled=raw.get("cancelled", False),
        )
        self.state = snap
        return snap

    def _emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        if self.ledger is not None:
            try:
                self.ledger.event(self.state.task_id, event_type, "loop-controller", payload)
            except Exception:
                pass
