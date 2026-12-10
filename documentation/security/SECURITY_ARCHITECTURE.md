# Security Architecture

Open Incursion enforces defense-in-depth across its local platform server, agent orchestration plane, MCP gateway, and multi-tenant SaaS security controls (`src/security/`).

## Trust Zones

1. **Human Operator Zone:** Retains final approval authority for destructive operations, production patches, and external credentials.
2. **Platform & API Control Plane (`src/open_incursion/platform/server.py`, `src/open_incursion/engine/master.py`):** Serves the unified UI and `/api/v1/*` endpoints, enforcing security headers, CORS/CSRF/SSRF guards, rate limiting, and session/auth validation.
3. **Deterministic Security Plane (`src/security/`):** Python 3.10+ stdlib modules implementing authentication, deny-by-default RBAC, tenant isolation, RLS simulation, input validation, file/webhook verification, secret redaction, audit logging, and the 19-point `SecurityReviewEngine`.
4. **AI Reasoning Plane (`AiProviderRouter`):** Optional AI-assisted security review (`POST /api/v1/security/ai-review`). AI findings are never trusted directly; they are gated by `SecurityReviewEngine.validate_ai_review(...)`.

## Control Flow

```text
Request -> Security Headers & CORS/CSRF/SSRF -> SlidingWindowRateLimiter
        -> AuthManager / SessionManager -> AuthorizationEngine (Deny-by-Default)
        -> TenantIsolationGuard / DatabaseRlsGuard -> InputValidator
        -> Handler / MasterEngine -> SecurityAuditLogger & SecurityMonitor
```

## Key Design Principles

- **Deny by Default:** Unmapped roles, missing permissions, or cross-tenant requests are rejected (`RbacDebugger`, `AuthorizationEngine`).
- **Truthful Verification:** `SecurityReviewEngine` assigns `ControlStatus` (`NOT IMPLEMENTED`, `PARTIALLY IMPLEMENTED`, `IMPLEMENTED`, `VERIFIED`, `FAILED`, `NOT APPLICABLE`) strictly from deterministic code and test evidence.
- **No Plaintext Secrets:** Credentials are read from environment variables (`OPEN_INCURSION_*`), never committed to git or URL query strings (`UrlConfig.sanitize_callback_url`).
