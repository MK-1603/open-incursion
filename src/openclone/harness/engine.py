"""Unified Harness Engineering Engine integrating sandbox, policies, context, quality, recovery, and loop execution."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.openclone.autonomous.models import ExecutionMode
from src.openclone.harness.context_manager import ContextManager
from src.openclone.harness.environment import ExecutionEnvironment
from src.openclone.harness.evaluation import HarnessQualityGate
from src.openclone.harness.observability import ExecutionReport, HarnessObserver
from src.openclone.harness.policy import HarnessPolicyConfig, HarnessPolicyEnforcer
from src.openclone.harness.sandbox import SandboxExecutor, SandboxResult
from src.openclone.harness.security import HarnessSecurityPolicy
from src.openclone.harness.verification import HarnessVerifier
from src.openclone.loop.controller import ExecuteFn
from src.openclone.loop.engine import LoopEngine
from src.openclone.loop.repair_executor import RepairStrategyFn
from src.openclone.loop.retry_policy import TerminalState
from src.openclone.loop.telemetry import LoopExecutionReport
from src.openclone.quality.evaluator import QualityEvaluationReport
from src.openclone.runtime.workforce import Ledger


class HarnessEngine:
    """Controls bounded, observable, security-enforced execution environments around agents and workflows."""

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        mode: ExecutionMode = ExecutionMode.STANDARD,
        policy_config: Optional[HarnessPolicyConfig] = None,
        max_context_tokens: int = 32_000,
    ):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        cfg = policy_config or HarnessPolicyConfig(mode=mode)
        self.policy_enforcer = HarnessPolicyEnforcer(self.workspace_root, cfg)
        self.security: HarnessSecurityPolicy = self.policy_enforcer.security
        self.sandbox = SandboxExecutor(self.security)
        self.context = ContextManager(max_context_tokens=max_context_tokens)
        self.environment = ExecutionEnvironment(self.workspace_root)
        self.quality_gate = HarnessQualityGate(self.workspace_root)
        self.verifier = HarnessVerifier(self.workspace_root)
        self._memory_manager: Any = None

    def get_memory_manager(self) -> Any:
        """Lazily attach MemoryManager for persistent project memory recall."""
        if self._memory_manager is None:
            from src.openclone.memory.manager import MemoryManager
            self._memory_manager = MemoryManager(self.workspace_root)
        return self._memory_manager

    def attach_memory_context(self, query: str, limit: int = 5) -> int:
        """Retrieve relevant persistent memory records into ContextManager."""
        mm = self.get_memory_manager()
        try:
            records = mm.retrieval_engine.search(query=query, limit=limit) if hasattr(mm.retrieval_engine, "search") else []
            added = 0
            for idx, rec in enumerate(records):
                rec_id = getattr(rec, "record_id", f"mem-{idx}")
                content = getattr(rec, "content", str(rec))
                self.context.add_slice(f"memory-{rec_id}", "memory", content, pinned=False)
                self.context.add_memory_ref(str(rec_id))
                added += 1
            return added
        except Exception:
            return 0

    def run_sandboxed_command(
        self,
        argv: List[str],
        task_id: str = "task-cmd",
        agent_id: str = "harness-agent",
        skill_id: Optional[str] = None,
        risk_level: str = "LOW",
        approved: bool = False,
        timeout: int = 120,
    ) -> tuple[SandboxResult, ExecutionReport]:
        """Execute a single command inside the harness sandbox and record full observability."""
        report = ExecutionReport(
            project_id=self.workspace_root.name,
            task_id=task_id,
            agent_id=agent_id,
            skill_id=skill_id,
        )
        auth = self.policy_enforcer.authorize_action("execute", risk_level=risk_level, approved=approved)
        report.approval_history.append({"action": "execute", "risk_level": risk_level, **auth})
        if not auth["authorized"]:
            report.complete(TerminalState.NEEDS_APPROVAL.value)
            report.errors.append(str(auth["reason"]))
            return SandboxResult(False, 1, "", str(auth["reason"]), 0.0, self.sandbox.get_isolation_mode(), argv), report

        ledger = Ledger(self.workspace_root)
        observer = HarnessObserver(self.workspace_root, ledger=ledger)
        try:
            self.environment.save_checkpoint(report.execution_id, "SANDBOX_START", {"argv": argv})
            res = self.sandbox.run(argv, timeout=timeout, approved=approved)
            report.tool_calls.append({"tool": argv[0], "exit_code": res.exit_code, "isolation_mode": res.isolation_mode})
            report.verification_evidence = {"isolation_mode": res.isolation_mode, "exit_code": res.exit_code}
            report.complete(TerminalState.SUCCESS.value if res.success else TerminalState.FAILED.value)
            if not res.success:
                report.errors.append(res.stderr or res.stdout or f"Exited with {res.exit_code}")
            observer.record(report, "HARNESS_COMMAND_EXECUTED", {"exit_code": res.exit_code, "success": res.success})
            ledger.commit()
            observer.persist_report(report)
            self.environment.save_checkpoint(report.execution_id, report.current_status, report.to_dict())
            return res, report
        finally:
            ledger.close()

    def run_controlled_loop(
        self,
        task_id: str = "task-loop",
        agent_id: str = "loop-engineering-agent",
        skill_id: str = "loop-engineering",
        execute_fn: Optional[ExecuteFn] = None,
        verify_command: Optional[List[str]] = None,
        regression_command: Optional[List[str]] = None,
        repair_strategy: Optional[RepairStrategyFn] = None,
        approved: bool = False,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> tuple[LoopExecutionReport, ExecutionReport]:
        """Run a LoopEngine execution governed by Harness checkpoints, context budgets, and ledger."""
        report = ExecutionReport(
            project_id=self.workspace_root.name,
            task_id=task_id,
            agent_id=agent_id,
            skill_id=skill_id,
        )
        ledger = Ledger(self.workspace_root)
        observer = HarnessObserver(self.workspace_root, ledger=ledger)
        try:
            self.context.add_slice("loop-task", "task", f"task_id={task_id} workspace={self.workspace_root.name}", pinned=True)
            self.environment.save_checkpoint(report.execution_id, "LOOP_INIT", {"task_id": task_id})

            loop_engine = LoopEngine(workspace_root=self.workspace_root, ledger=ledger)
            loop_res = loop_engine.execute_loop(
                task_id=task_id,
                execute_fn=execute_fn,
                verify_command=verify_command,
                regression_command=regression_command,
                repair_strategy=repair_strategy,
                max_attempts=self.policy_enforcer.mode_policy.max_retries,
                max_tokens=self.policy_enforcer.mode_policy.token_budget,
                max_duration_seconds=float(self.policy_enforcer.mode_policy.time_budget_seconds),
                approved=approved,
                cancel_check=cancel_check,
            )

            for chg in loop_res.applied_changes:
                report.changed_files.extend(chg.get("modified_files", []))
            report.resource_consumption = {
                **loop_res.resource_consumption,
                "context": self.context.snapshot(),
            }
            report.test_results = {"verifications": loop_res.verification_results}
            if loop_res.error_message:
                report.errors.append(loop_res.error_message)
            report.verification_evidence = self.verifier.verify_ledger()
            report.complete(loop_res.final_status.value)
            ledger.commit()
            observer.persist_report(report)
            self.environment.save_checkpoint(report.execution_id, report.current_status, report.to_dict())
            return loop_res, report
        finally:
            ledger.close()

    def evaluate_quality_gate(
        self,
        test_results: Optional[Dict[str, Any]] = None,
        open_findings: Optional[List[Dict[str, Any]]] = None,
        set_d_blueprint: Optional[Dict[str, Any]] = None,
        tasks: Optional[List[Dict[str, Any]]] = None,
    ) -> QualityEvaluationReport:
        """Evaluate 7-dimension quality gates combined with ledger hash verification."""
        ledger_status = self.verifier.verify_ledger()
        return self.quality_gate.evaluate(
            set_d_blueprint=set_d_blueprint,
            tasks=tasks,
            test_results=test_results,
            ledger_verified=bool(ledger_status.get("valid", True)),
            open_findings=open_findings,
        )
