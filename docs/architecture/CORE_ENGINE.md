# Core Engine — OpenClone 1.0.0

The OpenClone core engine coordinates deterministic engineering workflows without external runtime dependencies:

- **CommandRegistry (`src/openclone/terminal/command_registry.py`):** 144 commands across 14 groups with schema validation and permission classification (`READ`, `WRITE`, `EXECUTE`, `DESTRUCTIVE`).
- **IntelligenceHub (`src/openclone/intelligence/hub.py`):** Connects `AgentRegistry` (16 agents), `EngineeringIntelligenceService` (20 domains), `PromptRegistry`, `PromptBuilder`, `PromptExecutionEngine`, and `TerminalBackend`.
- **CapabilityVerificationEngine (`src/openclone/core/capability_verifier.py`):** Verifies 10 core capability domains via `openclone capabilities verify`.
- **DiagnosticManager (`src/openclone/lifecycle_checks.py`):** 15-point `openclone doctor` health check.
