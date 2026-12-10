# Agent Architecture (`src/openclone/workforce/agent_runtime.py` & `agents/`)

- **`AgentContract`:** Defines `agent_id`, `name`, `description`, `specialization`, `required_skills`, `available_tools`, `input_schema`, `output_schema`, `permission_requirements` (`PermissionType`), `evaluation_criteria`, and `version`.
- **`AgentRuntime`:** Manages `register()`, `discover()`, `configure()`, `initialize()`, `validate_capabilities()`, `execute()`, `send_message()`, and `shutdown()` across `AgentLifecycleState` (`REGISTERED -> CONFIGURED -> INITIALIZED -> RUNNING -> SHUTDOWN/FAILED`), emitting events to `OpenCloneCore.event_bus` and validating permissions through `HarnessPolicyEnforcer`.
