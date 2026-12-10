# Department Integration (`MKFrameworkBridge`, `AgentRuntime`, `SelfUpgradeEngine`)

- **MK Framework (`src/openclone/engineering/mk_framework.py`):** `MKFrameworkBridge.get_standards_for_department()` supplies methodologies, workflows (`WF-001`, `WF-009`, `WF-010`, `WF-014`), quality gates, governance, and resolved dependencies to all 8 pillars.
- **Ecosystem Agents (`src/openclone/workforce/ecosystem_agents.py`):** `register_ecosystem_agents()` registers and initializes 13 specialist agents in `AgentRuntime` under `HarnessEngine`.
- **Self-Upgrade Compatibility (`src/openclone/self_upgrade/engine.py`):** `plan_department_upgrade()` resolves inter-department dependencies before planning upgrades.
