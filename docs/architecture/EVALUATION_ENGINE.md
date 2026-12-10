# Evaluation Engine (`src/openclone/quality/`, `harness/evaluation.py`, `loop/verification.py`)

- **`QualityEvaluator` (`quality/evaluator.py`):** Scores 7 weighted dimensions (Project Definition, Architecture Quality, System Design Quality, Implementation Plan, Implementation Quality, Verification & Testing, Delivery Readiness) and emits `PASS` or `BLOCKED`.
- **`LoopVerifier` (`loop/verification.py`):** Executes real test/regression commands with zero silent-pass tolerance.
- **`HarnessQualityGate` & `HarnessVerifier` (`harness/`):** Combines `Ledger` hash-chain verification with `QualityEvaluator` release gating.
