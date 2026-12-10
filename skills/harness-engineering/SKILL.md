---
id: harness-engineering
name: harness-engineering
version: 2.2.0
category: security
description: Sandboxed AI execution environments, command/path policies, env secret isolation, context budgeting, quality gating, and crash recovery.
precedence: 6
maturity: L5_VERIFIED
---

# Harness Engineering Skill (`harness-engineering`)

**Version:** `2.2.0` | **Category:** `security` | **Precedence:** `6` | **Maturity:** `L5_VERIFIED`  
**Specification:** `docs/engineering-coverage/SPECIFICATIONS/50-harness-engineering.md`

## 1. Purpose
Provides the deterministic execution environment (`src.openclone.harness.HarnessEngine`) surrounding models, agents, and tools so permissions, sandboxing, context budgets, observability, quality evaluation, and checkpoint recovery are strictly enforced outside model prompts.

## 2. Trigger Conditions
- **Triggers:** `harness`, `harness engineering`, `sandbox`, `execution environment`, `isolation`, `context budget`, `checkpoint recovery`, `policy boundary`
- **Negative Triggers:** `static-copy-only`

## 3. Required Inputs
- Target `workspace_root`, `HarnessPolicyConfig` (`mode`, `allow_network`, `allow_writes`, `allowed_commands`), and risk/approval context.

## 4. Required Tools
- `src.openclone.harness.HarnessEngine`
- `src.openclone.harness.SandboxExecutor` & `HarnessSecurityPolicy`
- `src.openclone.harness.ContextManager` & `ExecutionEnvironment`
- `src.openclone.quality.evaluator.QualityEvaluator` & `Ledger`

## 5. Execution Workflow
1. Initialize `HarnessPolicyEnforcer` and strip secret env keys (`*_KEY`, `*_SECRET`, `*_TOKEN`, `PASSWORD`).
2. Enforce path confinement (`confine_path`) and command allowlist/shell-metacharacter rejection (`validate_command`).
3. Bound task and memory context inside `ContextManager`.
4. Save execution checkpoint (`ExecutionEnvironment.save_checkpoint`) prior to command/loop execution.
5. Run inside `SandboxExecutor` (`shell=False`, truthful `OS_SUBPROCESS_CONFINED` reporting) or `HarnessEngine.run_controlled_loop()`.
6. Evaluate 7-dimension `HarnessQualityGate` and verify `.openclone/audit.db` hash chain.

## 6. Security Requirements
- Never trust raw subprocesses as full container VMs; label isolation mode truthfully.
- Block `shell=True`, shell metacharacters, path traversal (`..`), and unapproved dangerous binaries.
- Redact all secrets from stdout/stderr/telemetry before persisting `.openclone/telemetry/*.json`.

## 7. Failure Handling
- Policy denials raise `OpenCloneHarnessError` or return `NEEDS_APPROVAL`.
- Interrupted runs recover from `.openclone/harness_checkpoints/<execution_id>.json` or invoke atomic `rollback_checkpoint()`.

## 8. Verification Requirements
- `Ledger.verify_chain()` passes cleanly.
- Quality evaluator passes (`release_verdict == "PASS"`) when releasing.

## 9. Output Format
Structured `SandboxResult` and unified `ExecutionReport` persisted cleanly under `.openclone/telemetry/` and SQLite `Ledger`.

## 10. Completion Criteria
- Checkpoints committed, telemetry redacted and saved, ledger hash-chain valid, and release gate ready.
