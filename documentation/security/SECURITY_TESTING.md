# Security Testing

## Automated Test Suites

Open Incursion validates its security posture through deterministic pytest suites and CI checks:

- **Platform Integration (`tests/test_platform_integration.py` / `tests/test_open_incursion_platform.py`):** Verifies `UrlConfig` open-redirect/callback sanitization, `CredentialManager` env-only loading and redaction, and `IndependentReviewEngine` no-self-approval isolation.
- **Security & Debugger Suite (`tests/test_security_and_debugger.py`):** Tests all 19 SaaS controls, `SlidingWindowRateLimiter`, `CorsPolicy`/`CsrfProtector`/`SsrfGuard`, `InputValidator`, `FileSecurityValidator`, `WebhookSecurityVerifier`, `build_security_headers`, `DependencyScanner`, all 12 `RbacDebugger` scenarios, and the `POST /api/v1/security/ai-review` deterministic validation gate.
- **Secret Scanning (`tools/scan_secrets.py`):** Scans tracked files, staged diffs, and working tree for leaked keys/tokens.

## Verification Standard

Per project policy, a security control may only be reported as `VERIFIED` after its corresponding implementation and tests have been executed and observed passing.
