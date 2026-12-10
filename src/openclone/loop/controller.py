"""Core bounded Loop Engineering controller: PLAN->EXECUTE->OBSERVE->TEST->ANALYZE->REPAIR->REVERIFY->COMPLETE."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, List, Optional

from src.openclone.loop.budget_manager import BudgetConfig, BudgetManager
from src.openclone.loop.failure_analyzer import FailureAnalyzer
from src.openclone.loop.repair_executor import RepairExecutor, RepairStrategyFn
from src.openclone.loop.retry_policy import LoopStage, RetryPolicy, TerminalState
from src.openclone.loop.state_manager import LoopStateManager
from src.openclone.loop.telemetry import LoopExecutionReport, LoopTelemetry
from src.openclone.loop.verification import LoopVerifier, VerificationResult


ExecuteFn = Callable[[int], tuple[bool, str, int]]


class LoopController:
    """Executes a bounded, observable, recoverable feedback loop."""

    def __init__(
        self,
        workspace_root: Path,
        task_id: str = "task-loop",
        retry_policy: Optional[RetryPolicy] = None,
        budget_config: Optional[BudgetConfig] = None,
        ledger: object = None,
    ):
        self.workspace_root = Path(workspace_root).resolve()
        self.retry_policy = retry_policy or RetryPolicy()
        self.budget = BudgetManager(budget_config or BudgetConfig(max_attempts=self.retry_policy.max_attempts))
        self.state_manager = LoopStateManager(self.workspace_root, task_id=task_id, ledger=ledger)
        self.repair_executor = RepairExecutor(self.workspace_root)
        self.verifier = LoopVerifier(self.workspace_root)

    def run(
        self,
        execute_fn: Optional[ExecuteFn] = None,
        verify_command: Optional[List[str]] = None,
        regression_command: Optional[List[str]] = None,
        repair_strategy: Optional[RepairStrategyFn] = None,
        approved: bool = False,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> LoopExecutionReport:
        """Execute complete bounded loop until verified SUCCESS or explicit terminal failure."""
        self.state_manager.transition(LoopStage.PLAN, {"verify_command": verify_command or ["pytest"]})

        consecutive_same_sig = 0
        last_sig: Optional[str] = None
        last_error_msg: Optional[str] = None
        initial_run_needed = execute_fn is not None

        while True:
            if cancel_check and cancel_check():
                self.state_manager.cancel("Cancelled prior to loop attempt.")
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    TerminalState.CANCELLED,
                    "Loop cancelled by caller.",
                )

            budget_breach = self.budget.check_limits()
            if budget_breach is not None:
                self.state_manager.finalize(budget_breach)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    budget_breach,
                    last_error_msg or f"Loop terminated due to {budget_breach.value}.",
                )

            self.budget.record_attempt(tokens=250, tool_calls=1)
            attempt = self.budget.attempts_used
            self.state_manager.state.attempt = attempt

            limit_after_increment = self.budget.check_limits()
            if limit_after_increment is not None:
                self.state_manager.finalize(limit_after_increment)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    limit_after_increment,
                    last_error_msg or f"Budget limit exceeded at attempt {attempt}.",
                )

            # EXECUTE + OBSERVE (when execution callback is supplied)
            if initial_run_needed or execute_fn is not None:
                self.state_manager.transition(LoopStage.EXECUTE, {"attempt": attempt})
                exec_ok, exec_out, exec_code = execute_fn(attempt) if execute_fn else (True, "", 0)
                initial_run_needed = False
                self.state_manager.transition(LoopStage.OBSERVE, {"attempt": attempt, "exit_code": exec_code})
                if not exec_ok:
                    v_res = VerificationResult(
                        passed=False,
                        exit_code=exec_code or 1,
                        summary="Primary execution failed.",
                        output=exec_out,
                    )
                else:
                    self.state_manager.transition(LoopStage.TEST, {"attempt": attempt})
                    v_res = self.verifier.run_command(verify_command)
            else:
                self.state_manager.transition(LoopStage.TEST, {"attempt": attempt})
                v_res = self.verifier.run_command(verify_command)

            self.state_manager.record_verification({
                "attempt": attempt,
                "passed": v_res.passed,
                "exit_code": v_res.exit_code,
                "executed_count": v_res.executed_count,
                "passed_count": v_res.passed_count,
                "summary": v_res.summary,
            })

            if v_res.passed and regression_command:
                reg_res = self.verifier.run_command(regression_command)
                self.state_manager.record_verification({
                    "attempt": attempt,
                    "regression": True,
                    "passed": reg_res.passed,
                    "exit_code": reg_res.exit_code,
                    "summary": reg_res.summary,
                })
                if not reg_res.passed:
                    v_res = reg_res

            if v_res.passed:
                self.state_manager.finalize(TerminalState.SUCCESS)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    TerminalState.SUCCESS,
                )

            # ANALYZE FAILURE
            self.state_manager.transition(LoopStage.ANALYZE, {"attempt": attempt, "exit_code": v_res.exit_code})
            diagnosis = FailureAnalyzer.classify(v_res.output or v_res.summary, v_res.exit_code)
            last_error_msg = f"[{diagnosis.category.value}] {diagnosis.root_cause}"
            self.state_manager.record_failure({
                "attempt": attempt,
                **diagnosis.to_dict(),
                "output_excerpt": (v_res.output or "")[:400],
            })

            if diagnosis.requires_human_approval and not approved:
                self.state_manager.finalize(TerminalState.BLOCKED)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    TerminalState.BLOCKED,
                    last_error_msg,
                )

            if diagnosis.signature == last_sig:
                consecutive_same_sig += 1
            else:
                consecutive_same_sig = 1
                last_sig = diagnosis.signature

            if not self.retry_policy.can_retry(attempt, diagnosis.category):
                self.state_manager.finalize(TerminalState.FAILED)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    TerminalState.FAILED,
                    last_error_msg,
                )

            # REPAIR
            self.state_manager.transition(LoopStage.REPAIR, {"attempt": attempt, "strategy": diagnosis.suggested_strategy})
            if repair_strategy is None:
                # Never fabricate success when no deterministic repair generator exists
                self.state_manager.finalize(TerminalState.FAILED)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    TerminalState.FAILED,
                    f"{last_error_msg} (no authorized repair strategy provided)",
                )

            patches = repair_strategy(diagnosis, attempt)
            outcome = self.repair_executor.apply_patches(patches, approved=approved)
            if outcome.requires_approval:
                self.state_manager.finalize(TerminalState.NEEDS_APPROVAL)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    TerminalState.NEEDS_APPROVAL,
                    outcome.reason,
                )
            if not outcome.applied:
                if consecutive_same_sig >= self.retry_policy.max_consecutive_identical_failures:
                    self.state_manager.finalize(TerminalState.FAILED)
                    return LoopTelemetry.build_report(
                        self.state_manager.state.to_dict(),
                        self.budget.snapshot(),
                        TerminalState.FAILED,
                        f"{last_error_msg} ({outcome.reason})",
                    )
                continue

            self.state_manager.record_change({
                "attempt": attempt,
                "modified_files": outcome.modified_files,
                "reason": outcome.reason,
            })

            # REVERIFY immediately on the same verification command (+ regression if configured)
            self.state_manager.transition(LoopStage.REVERIFY, {"attempt": attempt})
            reverify_res = self.verifier.run_command(verify_command)
            if reverify_res.passed and regression_command:
                reg_after = self.verifier.run_command(regression_command)
                if not reg_after.passed:
                    reverify_res = reg_after

            self.state_manager.record_verification({
                "attempt": attempt,
                "reverify": True,
                "passed": reverify_res.passed,
                "exit_code": reverify_res.exit_code,
                "executed_count": reverify_res.executed_count,
                "passed_count": reverify_res.passed_count,
                "summary": reverify_res.summary,
            })

            if reverify_res.passed:
                self.state_manager.finalize(TerminalState.SUCCESS)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    TerminalState.SUCCESS,
                )

            # Repair did not pass re-verification -> rollback & continue only if attempts remain
            self.repair_executor.rollback(outcome.backup_map)
            delay = self.retry_policy.delay_for_attempt(attempt)
            if delay > 0:
                time.sleep(delay)
            if attempt >= self.retry_policy.max_attempts:
                self.state_manager.finalize(TerminalState.FAILED)
                return LoopTelemetry.build_report(
                    self.state_manager.state.to_dict(),
                    self.budget.snapshot(),
                    TerminalState.FAILED,
                    f"Re-verification failed after repair and rollback: {reverify_res.summary}",
                )
