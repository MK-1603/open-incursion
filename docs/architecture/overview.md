# Architecture Overview

Open Incursion `0.1.0` is a Python 3.10+ standard-library-only engineering intelligence platform structured around three top-level source packages under `src/`:

- `src/open_incursion/` — Core orchestration, planning, memory, independent review, MCP integration, AI provider routing, monitoring, URL config, and the browser-first HTTP/REST/SSE platform server.
- `src/security/` — 19-point SaaS security controls (`SecurityReviewEngine`), RBAC permission matrix and scenario debugger (`RbacDebugger`), and enforcement guards (auth, authz, CORS/CSRF/SSRF, rate limiting, tenant isolation, secret management, audit logging).
- `src/debugger/` — 15-component diagnostic and verification subsystem (`MasterDebugger`, 12 specialized domain debuggers, `RootCauseAnalyzer`, and `RegressionVerificationEngine`).

## System Boundaries

1. **Planning-Only Boundary**: `PlanningEngine` (`src/open_incursion/planning/engine.py`) enforces `assert_planning_only()` and rejects mutating actions (`write_target_file`, `edit_target_file`, `delete_target_file`, `apply_patch`, `git_commit`, `git_push`, `create_branch`, `modify_pr`, `deploy_target`) with `PlanningBoundaryError`.
2. **Evidence & Approval Governance**: `MemoryEngine` (`src/open_incursion/memory/engine.py`) tags records with five-tier `EvidenceClassification` (`directly_observed`, `documentation`, `agent_interpretation`, `assumption`, `unknown`) and tracks lifecycle states from `CAPTURED`/`PROPOSED` through `APPROVED`/`SUPERSEDED`/`ARCHIVED`.
3. **Independent Review Isolation**: `IndependentReviewEngine` (`src/open_incursion/review/independent.py`) isolates reviewer context via `ReviewPacket` and refuses to simulate independence when `fresh_context_available` is `False` (`NOT_PERFORMED_NO_ISOLATION`).
4. **Truthful Status Reporting**: `McpServerRegistry` and `AiProviderRegistry` report actual configuration and connection states (`Not configured`, `Configured`, `Authentication required`, `Connected`, etc.) without fabricating readiness.

## Platform Surface

`PlatformServer` (`src/open_incursion/platform/server.py`) serves:
- **14-section Browser UI** across routes defined in `NAMED_UI_ROUTES` (`/` through `/execution-history`).
- **REST API (`/api/v1/*`)** for health, overview, MCP servers/core, AI providers, memory, URLs, security, debugger diagnostics, planning execution, and independent review.
- **SSE Stream (`/api/v1/events`)** backed by `RealtimeEventPublisher`.
