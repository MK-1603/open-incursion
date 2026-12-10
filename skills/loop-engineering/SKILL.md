---
id: loop-engineering
name: loop-engineering
version: 2.2.0
category: reliability
description: Bounded PLAN->EXECUTE->OBSERVE->TEST->ANALYZE->REPAIR->REVERIFY->COMPLETE feedback loops with budget enforcement, failure classification, and rollback.
precedence: 17
maturity: L5_VERIFIED
---

# Loop Engineering Skill (`loop-engineering`)

**Version:** `2.2.0` | **Category:** `reliability` | **Precedence:** `17` | **Maturity:** `L5_VERIFIED`  
**Specification:** `docs/engineering-coverage/SPECIFICATIONS/49-loop-engineering.md`

## 1. Purpose
Executes bounded, observable, crash-recoverable feedback loops (`src.open_incursion.loop.LoopEngine`) so test failures, build errors, and runtime faults are analyzed, atomically repaired when authorized, re-verified against regression checks, and rolled back on failure.

## 2. Trigger Conditions
- **Triggers:** `loop engineering`, `ralph loop`, `bounded retry`, `test repair`, `self-healing loop`, `execute-verify loop`, `auto repair`, `failure analysis`
- **Negative Triggers:** `static-docs-only`, `unbounded-loop`

## 3. Required Inputs
- Target workspace path, verification command (`pytest` or build command), optional regression command, `BudgetConfig` (`max_attempts`, `max_tokens`, `max_duration_seconds`, `max_tool_calls`), and optional authorized `RepairStrategyFn`.

## 4. Required Tools
- `src.open_incursion.loop.LoopEngine` / `LoopController`
- `src.open_incursion.loop.FailureAnalyzer` & `RepairExecutor`
- `src.open_incursion.loop.LoopVerifier` (strictly non-silent command verification)

## 5. Execution Workflow
1. `PLAN`: Resolve verification targets and initialize checkpoints in `.Open Incursion/loop_state/`.
2. `EXECUTE` & `OBSERVE`: Execute primary action inside harness boundary (`Open Incursion.harness`).
3. `TEST`: Run real verification command via `LoopVerifier`.
4. `ANALYZE`: Classify failure category (`test_failure`, `build_failure`, `import_failure`, `type_error`, `lint_error`, `runtime_exception`, `integration_failure`, `security_failure`, `configuration_failure`, `syntax_error`, `timeout`).
5. `REPAIR`: Apply AST-validated, workspace-confined patches with backup snapshots.
6. `REVERIFY`: Re-run original failing checks + regression checks. Roll back automatically if verification still fails.
7. `COMPLETE`: Emit final `TerminalState` (`SUCCESS`, `FAILED`, `BLOCKED`, `CANCELLED`, `TIMEOUT`, `BUDGET_EXCEEDED`, `NEEDS_APPROVAL`).

## 6. Security Requirements
- Halt immediately with `BLOCKED` on `security_failure`.
- Require `approved=True` (`NEEDS_APPROVAL`) before patching sensitive files (`.env`, `security`, `.github`, `pyproject.toml`, ledger).
- Enforce workspace path confinement; never run `shell=True`.

## 7. Failure Handling
- Identical consecutive failures exceeding `max_consecutive_identical_failures` halt repair early.
- Failed re-verification restores backup snapshots via `RepairExecutor.rollback()`.

## 8. Verification Requirements
- Zero exceptions swallowed as passes.
- Fresh `exit_code == 0` observed on `LoopVerifier` after final patch.

## 9. Output Format
`LoopExecutionReport` (`execution_id`, `task_id`, `final_status`, `current_stage`, `attempts`, `previous_failures`, `applied_changes`, `verification_results`, `resource_consumption`).

## 10. Completion Criteria
- Loop terminates in explicit `TerminalState` with checkpoint saved and audit events committed cleanly.
