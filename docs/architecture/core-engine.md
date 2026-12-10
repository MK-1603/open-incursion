# Core Engine

`MasterOrchestrator` (aliased as `MasterEngine` in `src/open_incursion/engine/master.py`) is the central thread-safe coordinator connecting Open Incursion's planning, memory, review, MCP, AI provider, security, and debugging subsystems.

## Subsystems Coordinated by `MasterOrchestrator`

| Subsystem | Module | Primary Class(es) | Responsibility |
| :--- | :--- | :--- | :--- |
| Planning | `src/open_incursion/planning/engine.py` | `PlanningEngine`, `AiIdeHandoffPackager` | 3 planning modes (`new_project`, `existing_project`, `implementation_planning`), 20-stage discovery (`TWENTY_STAGES`), 16-section `ApprovedImplementationPlan`. |
| Memory | `src/open_incursion/memory/engine.py` | `MemoryEngine` | Versioned records across 13 `MemoryCategory` values, typed graph edges (`RelationType`), conflict detection, and secret rejection (`SecretRejectedError`). |
| Review | `src/open_incursion/review/independent.py` | `IndependentReviewEngine` | Isolated `ReviewPacket` creation, `AG-112`..`AG-116` reviewer roles, append-only findings registry. |
| MCP | `src/open_incursion/mcp/` | `McpServerRegistry`, `McpClientManager`, `OpenIncursionCoreMcpServer`, `ToolExecutionGateway` | External MCP server lifecycle and read-only Core MCP exposure. |
| Providers | `src/open_incursion/providers/router.py` | `AiProviderRegistry`, `AiTaskRouter` | Provider configuration status and capability/privacy-aware `RoutingDecision` selection. |
| Security & Policy | `src/open_incursion/security/policy.py`, `src/security/` | `PolicyEngine`, `CredentialManager`, `AuditLogger`, `SecurityReviewEngine`, `RbacDebugger` | Least-privilege checks, env-only credential references, secret redaction, 19-point SaaS controls, and RBAC evaluation. |
| Debugger | `src/debugger/master.py` | `MasterDebugger` | 15-component diagnostics, root-cause analysis, and regression verification. |
| Monitoring | `src/open_incursion/monitoring/events.py` | `RealtimeEventPublisher`, `ConnectionHealth` | Event publishing and SSE subscriber fan-out. |

## Core Execution Flows

1. **`execute_planning(...)`**:
   - Enforces `self.planning.assert_planning_only("plan_execute")`.
   - Queries `MemoryEngine` for prior context and routes the planning task via `AiTaskRouter`.
   - Produces a 16-section `ApprovedImplementationPlan` and persists the plan, requirements (`IMPLEMENTS` edges), and audit findings (`DERIVED_FROM` edges) in `MemoryEngine` as `PROPOSED`.
   - Syncs project state to `OpenIncursionCoreMcpServer` and emits a `planning.executed` event.
2. **`run_independent_review(...)`**:
   - Builds an isolated `ReviewPacket` (excluding drafter conversation and private reasoning keys).
   - Evaluates the artifact via `IndependentReviewEngine` and emits `review.completed`.
3. **`get_overview(...)`**:
   - Aggregates active plans, memory summary, reviews, MCP server statuses, provider snapshots, URL configuration, security overview, and debugger overview.
