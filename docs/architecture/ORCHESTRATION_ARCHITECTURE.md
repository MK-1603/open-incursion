# Orchestration Architecture (`src/openclone/orchestration/` & `src/openclone/loop/`)

- **`UniversalMasterOrchestrator` (`orchestration/master.py`):** Coordinates `ReverseEngineeringEngine -> HarnessEngine -> LoopEngine -> QualityEvaluator` (`run_integrated_upgrade_pipeline()`), multi-methodology pipelines, and `GlobalCapabilityMap`.
- **`LoopController` & `LoopEngine` (`loop/`):** Executes bounded `PLAN -> EXECUTE -> OBSERVE -> TEST -> ANALYZE -> REPAIR -> REVERIFY -> COMPLETE` cycles governed by `BudgetManager` (attempts, tokens, duration, tool calls), `RetryPolicy`, `FailureAnalyzer`, `RepairExecutor` (AST-validated with rollback), and `LoopVerifier` (no silent-pass).
