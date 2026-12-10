# Agent Debugging

`AgentDebugger`, `McpDebugger`, and `WorkflowDebugger` (`src/debugger/specialized.py`) diagnose failures in autonomous agent execution, MCP tool calls, and multi-step workflows (`MasterEngine`, `McpServerRegistry`, `AiProviderRouter`).

## Common Failure Classes

- **Provider Routing & Fallback:** `AiProviderRouter` failing to route or fall back when a provider key is missing or rate-limited.
- **Independent Review Isolation:** `IndependentReviewEngine` rejecting self-approval where author and reviewer identities collide.
- **MCP Tool / Resource Errors:** Unknown tool names, schema validation failures, or read-only boundary violations in `OpenIncursionCoreMcpServer`.
- **Agent Capability Bypass / Stall:** Agent attempting an unauthorized action blocked by `RbacDebugger`/`AuthorizationEngine`, or stalling on a missing dependency in `WorkflowDebugger`.

## Diagnostic Workflow

Inspect session state via `GET /api/v1/debugger/sessions` and run `POST /api/v1/debugger/diagnose` with the agent/workflow event trace to isolate whether the root cause is provider config, MCP contract, RBAC policy, or workflow state.
