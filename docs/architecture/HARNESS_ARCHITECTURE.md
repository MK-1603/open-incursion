# Harness Architecture (`src/openclone/harness/`)

`HarnessEngine` (`engine.py`) provides a bounded, observable, policy-enforced execution environment:
- **Policy & Permissions (`policy.py`, `security.py`):** `HarnessPolicyEnforcer` enforces `PermissionType` (`READ`, `WRITE`, `EXECUTE`, `NETWORK`, `INSTALL`, `DEPLOY`, `ADMIN`) and `ExecutionModePolicy`; `HarnessSecurityPolicy` enforces workspace path confinement, command allowlists, shell metacharacter blocking, and environment secret stripping.
- **Sandbox (`sandbox.py`):** `SandboxExecutor` runs non-shell (`shell=False`, `stdin=subprocess.DEVNULL`) confined OS subprocesses (`OS_SUBPROCESS_CONFINED`).
- **Context & Memory (`context_manager.py`, `engine.py`):** `ContextManager` manages token-budgeted `ContextSlice`s and lazy `MemoryManager` recall (`attach_memory_context()`).
- **Environment & Observability (`environment.py`, `observability.py`, `verification.py`, `evaluation.py`):** Checkpoints/rollback, JSON telemetry reports, SQLite `Ledger` verification, and `HarnessQualityGate`.
