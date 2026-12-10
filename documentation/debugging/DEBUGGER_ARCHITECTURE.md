# Debugger Architecture

Open Incursion's autonomous debugging system (`src/debugger/`) is structured around a coordinating `MasterDebugger` (`src/debugger/master.py`), 12 domain-specialized debuggers (`src/debugger/specialized.py`), a cross-module `RootCauseAnalyzer` (`src/debugger/root_cause.py`), and a `RegressionVerificationEngine` (`src/debugger/regression.py`) — 15 components in total, implemented in Python 3.10+ stdlib.

## 15-Component Inventory

1. `MasterDebugger` — Orchestrates triage, specialist routing, reproduction, patch proposals, and verification.
2. `CodeDebugger` — Static/syntax, import, and type/contract defect diagnosis.
3. `RuntimeDebugger` — Exception traces, state corruption, and process/env failures.
4. `ApiDebugger` — HTTP status, routing, header, CORS/CSRF, and payload contract errors.
5. `DatabaseDebugger` — SQLite/SQL query errors, schema mismatches, and RLS predicate failures.
6. `IntegrationDebugger` — External provider, webhook, and OAuth/callback failures.
7. `McpDebugger` — MCP server registration, tool schema, and resource read failures.
8. `AgentDebugger` — Agent loop stalls, tool-call failures, and capability/handoff errors.
9. `WorkflowDebugger` — Multi-step workflow state transitions and dependency deadlocks.
10. `SecurityDebugger` — Auth/authz denials, SSRF/SQLi blocks, and header/secret findings.
11. `PerformanceDebugger` — Latency bottlenecks, N+1 patterns, and rate-limiter contention.
12. `DependencyDebugger` — Missing/conflicting packages and supply-chain/version mismatches.
13. `UiDebugger` — Dashboard/UI route resolution, SSE stream, and frontend state errors.
14. `RootCauseAnalyzer` — Traces symptoms across module boundaries to the originating defect.
15. `RegressionVerificationEngine` — Executes targeted and suite-wide tests to prove fixes hold.

## Platform Integration

Exposed via `MasterEngine` (`src/open_incursion/engine/master.py`) and `PlatformServer` (`src/open_incursion/platform/server.py`):
- `GET /api/v1/debugger/overview`
- `GET /api/v1/debugger/sessions`
- `POST /api/v1/debugger/diagnose`
