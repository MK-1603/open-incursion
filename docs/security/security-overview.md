# Security Overview

Open Incursion's security architecture spans runtime policy enforcement in `src/open_incursion/security/policy.py`, URL/redirect validation in `src/open_incursion/config/urls.py`, and the 19-point security control & RBAC verification suite in `src/security/`.

## 1. Policy, Credentials & Audit Logging (`src/open_incursion/security/policy.py`)

- **Least-Privilege Hierarchy (`PermissionLevel`)**: `NONE (0)` -> `READ_METADATA (10)` -> `READ_CONTENT (20)` -> `CREATE_DRAFT (30)` -> `UPDATE_DRAFT (40)` -> `APPROVE (50)` -> `ADMINISTER_CONNECTION (60)`.
- **Data Classification (`DataClassification`)**: `PUBLIC`, `INTERNAL`, `CONFIDENTIAL`, `RESTRICTED`.
- **Environment-Only Credentials (`CredentialManager`)**: Registers metadata referencing environment variables (`env://<VAR_NAME>`); raw secret values are never stored in `CredentialRecord`.
- **Automatic Redaction (`AuditLogger`)**: Redacts Bearer tokens, `sk-*`, `ghp_*`, `github_pat_*`, `AIza*` keys, and sensitive field names (`secret`, `token`, `api_key`, `password`, `authorization`, `private_key`, etc.) as `[REDACTED]`.
- **Memory Secret Rejection (`MemoryEngine`)**: Submissions containing API keys, private keys, or credential assignments raise `SecretRejectedError`.

## 2. 19 SaaS Security Controls (`src/security/controls_19.py`)

`SecurityReviewEngine` deterministically evaluates 19 controls (`C01`–`C19`) and reports truthful statuses (`NOT IMPLEMENTED`, `PARTIALLY IMPLEMENTED`, `IMPLEMENTED`, `VERIFIED`, `FAILED`, `NOT APPLICABLE`) backed by real execution evidence:

- Authentication & session security (`auth.py`, `session_security.py`)
- Authorization & RBAC (`authz.py`, `src/security/rbac_debugger/`)
- Tenant isolation & database RLS (`tenant_isolation.py`, `database_rls.py`)
- API security, rate limiting, and headers (`api_security.py`, `rate_limiter.py`, `headers.py`)
- CORS, CSRF, and SSRF guards (`cors_csrf_ssrf.py`)
- Input validation, file security, and webhook verification (`input_validation.py`, `file_security.py`, `webhook_security.py`)
- Secret management, dependency scanning, audit logging, and monitoring (`secret_manager.py`, `dependency_scanner.py`, `audit_logger.py`, `monitoring.py`)

## 3. RBAC Debugger (`src/security/rbac_debugger/`)

`RbacDebugger` evaluates `AccessRequest`s against `ROLE_PERMISSION_MATRIX` with deny-by-default semantics and runs built-in authorization scenarios.

## 4. Security REST Endpoints

When `PlatformServer` is running:
- `GET /api/v1/security/overview` — Aggregated 19-control and RBAC status summary.
- `GET /api/v1/security/controls` — Full `C01`–`C19` control evaluation report.
- `GET /api/v1/security/rbac` — RBAC role-permission matrix and scenario results.
- `POST /api/v1/security/ai-review` — Routes and validates AI security review claims (`"ai_certifies_security": false` — AI never self-certifies security).
