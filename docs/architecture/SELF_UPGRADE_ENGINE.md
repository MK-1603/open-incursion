# Self-Upgrade Engine (`src/openclone/self_upgrade/`)

`SelfUpgradeEngine` (`engine.py`) governs safe, reversible self-upgrades:
- **Discovery (`discovery.py`):** `UpgradeDiscovery` scans for deprecated APIs, missing tests, and version drift.
- **Planning (`planner.py`):** `UpgradePlanner` builds `UpgradePlan` with problem, proposed solution, breaking-change risk, steps, tests, and rollback strategy.
- **Approval (`approval.py`):** `UpgradeApprovalGate` requires human approval and enforces separate critical approval for `self_upgrade/`, `harness/security.py`, `harness/policy.py`, `runtime/workforce.py`, and `security/`.
- **Execution (`executor.py`):** `UpgradeExecutor` validates workspace confinement & Python AST before atomic staged writes.
- **Validation (`validator.py`):** `UpgradeValidator` runs real verification commands and before/after comparisons.
- **Rollback (`rollback.py`) & Versioning (`versioning.py`):** `UpgradeRollback` restores pre-upgrade snapshots on validation failure; `VersionManager` records upgrade history in `.openclone/upgrade_history.json`.
