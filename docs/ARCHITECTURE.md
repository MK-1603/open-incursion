# Open Incursion Architecture

Open Incursion is a planning-first engineering intelligence platform implemented with **Python 3.10+ standard library only** (zero external runtime dependencies). It separates structured planning, authoritative project memory, independent review, Model Context Protocol (MCP) orchestration, AI provider routing, and browser-first platform delivery behind strict security and read-only boundaries.

## Core Design Principles

1. **Planning-Only Boundary**: `PlanningEngine` never mutates target repository code, branches, or deployments. Existing-project audits operate strictly in read-only mode.
2. **Truthful Connection & Provider Reporting**: Neither MCP servers nor AI providers ever fabricate `Connected` or `Operational` states. Unconfigured or unauthenticated integrations report `Not configured`, `Configured`, or `Authentication required`.
3. **Evidence Provenance**: All memory records, plan sections, and audit findings carry explicit classification (`directly_observed`, `documentation`, `agent_interpretation`, `assumption`, `unknown`).
4. **Elephant-Goldfish Independent Review**: Reviewers (`AG-113`..`AG-116`) receive only an isolated `ReviewPacket` stripped of drafter conversation/reasoning. If fresh-context isolation is unavailable at runtime, `IndependentReviewEngine` returns `NOT_PERFORMED_NO_ISOLATION` rather than simulating independence.
5. **Browser-First Platform UI**: `PlatformServer` serves a 14-section web application, JSON REST APIs, and an SSE event stream (`/api/v1/events`) with no CLI menus or terminal prompts.

## Module Architecture (`src/open_incursion/`)

```mermaid
flowchart TB
    UI["PlatformServer (platform/server.py)\n14-Section UI + REST + SSE"] --> Master["MasterOrchestrator (engine/master.py)"]
    Master --> Planning["PlanningEngine & AiIdeHandoffPackager\n(planning/engine.py)"]
    Master --> Memory["MemoryEngine (memory/engine.py)"]
    Master --> Review["IndependentReviewEngine (review/independent.py)"]
    Master --> Providers["AiProviderRegistry & AiTaskRouter\n(providers/router.py)"]
    Master --> MCP["McpServerRegistry, McpClientManager,\nToolExecutionGateway, OpenIncursionCoreMcpServer\n(mcp/)"]
    Master --> Monitoring["RealtimeEventPublisher & ConnectionHealth\n(monitoring/events.py)"]
    Master --> Security["CredentialManager, PolicyEngine, AuditLogger\n(security/policy.py)"]
    UI --> Config["UrlConfig (config/urls.py)"]
    MCP --> Security
    MCP --> Config
```

### Package & Module Inventory

| Module | Primary Symbols | Responsibility |
| :--- | :--- | :--- |
| `src/open_incursion/__init__.py` | `__version__` | Package root metadata. |
| `src/open_incursion/config/urls.py` | `UrlConfig`, `NAMED_UI_ROUTES` | Dev/prod base URLs, 14 named UI routes, open-redirect validation, credential-in-query rejection, SSRF endpoint validation. |
| `src/open_incursion/security/policy.py` | `CredentialManager`, `PolicyEngine`, `AuditLogger`, `PermissionLevel`, `DataClassification`, `CredentialStatus` | Env-var-only credential references (`env://VAR`), least-privilege policy checks, planning-only boundary enforcement, and automatic secret redaction in logs. |
| `src/open_incursion/mcp/server_registry.py` | `McpServerRegistry`, `McpServerConfig`, `McpCapability`, `McpConnectionStatus`, `McpTransport` | External MCP server catalog and truthful status lifecycle (`Not configured`, `Configured`, `Authentication required`, `Connected`, `Operational`, `Degraded`, `Failed`). |
| `src/open_incursion/mcp/health_monitor.py` | `ConnectionHealthMonitor`, `ConnectionHealthSnapshot` | Multi-dimensional MCP connection health tracking. |
| `src/open_incursion/mcp/client_manager.py` | `McpClientManager`, `McpClientError` | Manages MCP client lifecycles and protocol handshakes. |
| `src/open_incursion/mcp/gateway.py` | `ToolExecutionGateway`, `ToolInvocationRequest`, `NormalizedToolResult` | Policy-gated MCP tool invocation and normalized result envelopes. |
| `src/open_incursion/mcp/core_server.py` | `OpenIncursionCoreMcpServer` | Read-only Core MCP server (`MCP-001`) exposing project summary, planning stages, requirements, artifacts, and connection statuses. |
| `src/open_incursion/memory/engine.py` | `MemoryEngine`, `MemoryRecord`, `MemoryEdge`, `MemoryConflict`, `EvidenceClassification`, `ApprovalState`, `MemoryCategory`, `RelationType`, `SecretRejectedError` | Authoritative, versioned project memory with immutable approved versions, secret rejection, authority-ranked search, graph impact analysis, and conflict detection. |
| `src/open_incursion/planning/engine.py` | `PlanningEngine`, `PlanningMode`, `ApprovedImplementationPlan`, `PlanSection`, `AuditFinding`, `PlanningBoundaryError`, `AiIdeHandoffPackager`, `HandoffPackage`, `TWENTY_STAGES` | 3-mode planning (`new_project`, `existing_project` read-only audit, `implementation_planning`), 16-section implementation plan, and SHA-256 verified IDE handoff packages. |
| `src/open_incursion/review/independent.py` | `IndependentReviewEngine`, `ReviewPacket`, `ReviewFinding`, `ReviewReport`, `ReviewLifecycleState`, `FindingSeverity`, `FindingStatus`, `REVIEWER_ROLES` | Elephant-Goldfish isolated review workflow, runtime fresh-context check, and author self-approval prevention. |
| `src/open_incursion/providers/router.py` | `AiProviderRegistry`, `AiTaskRouter`, `AiProviderRouter`, `ProviderRecord`, `ModelRecord`, `RoutingRequest`, `RoutingDecision` | Separates direct model inference APIs from MCP hosts (e.g., ChatGPT as MCP host vs. OpenAI API), with privacy filtering and bounded fallback chains. |
| `src/open_incursion/monitoring/events.py` | `RealtimeEventPublisher`, `ConnectionHealth`, `RealtimeEvent`, `CONNECTION_STATUS_VOCABULARY` | Thread-safe SSE pub/sub, sensitive-field redaction, and `STALE` health detection. |
| `src/open_incursion/engine/master.py` | `MasterOrchestrator` | Central coordinator bridging planning, memory, review, MCP, providers, security, and monitoring. |
| `src/open_incursion/platform/server.py` | `PlatformServer`, `PlatformRequestHandler`, `create_server`, `main`, `PLATFORM_SECTIONS` | `ThreadingHTTPServer` serving the 14-section browser UI, REST endpoints, and SSE `/api/v1/events`. |

## Platform HTTP Endpoints & UI Routes

### REST & SSE Endpoints

| Method & Path | Purpose |
| :--- | :--- |
| `GET /` | Serves the 14-section browser-first Platform UI (`Dashboard`, `Agents`, `Skills`, `Workflows`, `Integrations`, `MCP`, `Projects`, `Repositories`, `Memory`, `Automation`, `Monitoring`, `Configuration`, `Security`, `Execution History`). |
| `GET /api/v1/health` | Returns server status, connection health snapshots, and recent event count. |
| `GET /api/v1/overview` | Returns `MasterOrchestrator` overview, platform sections, and named UI routes. |
| `GET /api/v1/mcp/servers` | Returns registered external MCP servers and their truthful statuses. |
| `GET /api/v1/mcp/core` | Returns `OpenIncursionCoreMcpServer` tools, resources, and prompts metadata. |
| `GET /api/v1/providers` | Returns `AiProviderRegistry` snapshot, usage summary, and provider statuses. |
| `GET /api/v1/memory` | Searches or snapshots `MemoryEngine` records (`?project_id=...&q=...`). |
| `GET /api/v1/urls` | Returns active `UrlConfig` environment, base URLs, and the 14 named UI routes. |
| `GET /api/v1/events` | Server-Sent Events (`text/event-stream`) stream; supports `?once=1` for single-frame health checks. |
| `POST /api/v1/planning/execute` | Executes planning via `MasterOrchestrator.execute_planning` and publishes `planning.executed`. |
| `POST /api/v1/review/run` | Runs independent review via `MasterOrchestrator.run_independent_review` and publishes `review.completed`. |

## Security Controls

- **Environment-Variable Credentials**: `CredentialManager` stores only `env://VAR_NAME` references and never persists or logs raw secret values.
- **Query & Redirect Validation**: `UrlConfig` rejects credentials in query parameters (`token`, `api_key`, `password`, etc.) and blocks open-redirect targets (disallowed hosts, backslash/control chars, non-HTTP schemes).
- **Redacted Telemetry**: Both `AuditLogger` and `RealtimeEventPublisher` redact sensitive keys and token patterns before recording or streaming events.
- **Memory Secret Rejection**: `MemoryEngine` raises `SecretRejectedError` if raw API keys or private keys are submitted to project memory.
