# 19-Point SaaS Security Checklist

`src/security/controls_19.py` (`SecurityReviewEngine`) evaluates 19 SaaS security controls deterministically. No control is marked `VERIFIED` without supporting code and test evidence.

## Control Inventory

| # | Control Area | Primary Module (`src/security/`) | Verification Basis |
|---|---|---|---|
| 1 | Authentication & Credential Hygiene | `auth.py` (`AuthManager`) | Token/password hashing, constant-time comparison, no hardcoded secrets |
| 2 | Deny-by-Default Authorization (RBAC) | `authz.py` (`AuthorizationEngine`), `rbac_debugger/` | `ROLE_PERMISSION_MATRIX` + 12 RBAC escalation/IDOR/bypass tests |
| 3 | Multi-Tenant Isolation | `tenant_isolation.py` (`TenantIsolationGuard`) | Strict `tenant_id` scoping on every resource access |
| 4 | Database Row-Level Security (RLS) | `database_rls.py` (`DatabaseRlsGuard`) | Parameterized queries + tenant predicate enforcement |
| 5 | API Security & Method/Schema Enforcement | `api_security.py` (`ApiSecurityGuard`) | Request validation, payload bounds, authz hooks |
| 6 | Input Validation & SQLi/XSS Sanitization | `input_validation.py` (`InputValidator`) | Pattern & length checks, path traversal rejection |
| 7 | Rate Limiting & Abuse Protection | `rate_limiter.py` (`SlidingWindowRateLimiter`) | Per-actor sliding-window throttling |
| 8 | CORS Policy Enforcement | `cors_csrf_ssrf.py` (`CorsPolicy`) | Explicit origin allowlist, no wildcard with credentials |
| 9 | CSRF Protection | `cors_csrf_ssrf.py` (`CsrfProtector`) | Signed/bound anti-CSRF token validation on state-changing requests |
| 10 | SSRF Protection | `cors_csrf_ssrf.py` (`SsrfGuard`) | Blocks loopback/link-local/private IP ranges & non-HTTP(S) schemes |
| 11 | File Upload & Path Confinement | `file_security.py` (`FileSecurityValidator`) | Extension/MIME/size checks + `realpath` confinement |
| 12 | Webhook Signature & Replay Protection | `webhook_security.py` (`WebhookSecurityVerifier`) | HMAC-SHA256 verification + timestamp skew/nonce replay window |
| 13 | Secret Management & Redaction | `secret_manager.py` (`SecretManager`) | Env-only loading, output/log redaction |
| 14 | Session Security | `session_security.py` (`SessionManager`) | Cryptographic session IDs, TTL/idle expiry, rotation/revocation |
| 15 | Immutable Security Audit Logging | `audit_logger.py` (`SecurityAuditLogger`) | Structured, redacted security event trail |
| 16 | Dependency & Supply-Chain Scanning | `dependency_scanner.py` (`DependencyScanner`) | Scans `pyproject.toml` / requirements for risky/unpinned packages |
| 17 | HTTP Security Headers | `headers.py` (`build_security_headers`) | CSP, `X-Content-Type-Options: nosniff`, `X-Frame-Options`, HSTS/Referrer-Policy |
| 18 | Security Monitoring & Anomaly Detection | `monitoring.py` (`SecurityMonitor`) | Tracks auth failures, rate-limit hits, and privilege-escalation alerts |
| 19 | Deterministic AI Review Gate | `controls_19.py` (`SecurityReviewEngine.validate_ai_review`) | Cross-checks AI findings against deterministic codebase evidence |
