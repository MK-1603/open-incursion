"""High-level Loop Engineering Engine facade integrating with OpenClone workflows."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, List, Optional

from src.openclone.loop.budget_manager import BudgetConfig
from src.openclone.loop.controller import ExecuteFn, LoopController
from src.openclone.loop.repair_executor import RepairStrategyFn
from src.openclone.loop.retry_policy import RetryPolicy
from src.openclone.loop.telemetry import LoopExecutionReport


class LoopEngine:
    """Unified entry point for bounded Loop Engineering verification & controlled repair."""

    def __init__(self, workspace_root: Optional[Path] = None, ledger: object = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.ledger = ledger

    def execute_loop(
        self,
        task_id: str = "task-loop",
        execute_fn: Optional[ExecuteFn] = None,
        verify_command: Optional[List[str]] = None,
        regression_command: Optional[List[str]] = None,
        repair_strategy: Optional[RepairStrategyFn] = None,
        max_attempts: int = 3,
        max_tokens: int = 128_000,
        max_duration_seconds: float = 300.0,
        approved: bool = False,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> LoopExecutionReport:
        """Run a bounded PLAN->EXECUTE->OBSERVE->TEST->ANALYZE->REPAIR->REVERIFY->COMPLETE cycle."""
        policy = RetryPolicy(max_attempts=max_attempts)
        budget = BudgetConfig(
            max_attempts=max_attempts,
            max_tokens=max_tokens,
            max_duration_seconds=max_duration_seconds,
        )
        controller = LoopController(
            workspace_root=self.workspace_root,
            task_id=task_id,
            retry_policy=policy,
            budget_config=budget,
            ledger=self.ledger,
        )
        return controller.run(
            execute_fn=execute_fn,
            verify_command=verify_command,
            regression_command=regression_command,
            repair_strategy=repair_strategy,
            approved=approved,
            cancel_check=cancel_check,
        )
