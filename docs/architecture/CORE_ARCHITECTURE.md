# Core Architecture (`src/openclone/core/`)

- **`OpenCloneCore` (`system.py`):** Central singleton coordinator managing `SystemState` (`BOOTSTRAP -> INITIALIZING -> READY -> ACTIVE -> PAUSED -> SHUTTING_DOWN`), subsystem registration, and `EventBus` pub/sub events.
- **`ModuleManager` (`modules.py`):** Discovers, validates, registers, and tracks `ModuleMetadata` and `ModuleState` across all subsystems including `openclone.harness`, `openclone.loop`, `openclone.engineering`, `openclone.reverse_engineering`, and `openclone.self_upgrade`.
- **`UnifiedCapabilityRegistry` (`capabilities.py`) & `DependencyGraphAnalyzer` (`dependencies.py`):** Tracks capability health and dependency graphs.
- **`OpenCloneError` (`errors.py`):** Structured error hierarchy with `ErrorCategory` and `ErrorCode`.
