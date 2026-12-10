# API Security

## Overview

API endpoints under `/api/v1/*` (`src/open_incursion/platform/server.py`) are protected by `src/security/api_security.py` (`ApiSecurityGuard`), `rate_limiter.py`, `cors_csrf_ssrf.py`, `input_validation.py`, and `headers.py`.

## Controls

- **Security Headers (`build_security_headers`):** Sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Content-Security-Policy` on HTTP responses.
- **Rate Limiting (`SlidingWindowRateLimiter`):** Enforces per-client sliding-window request quotas to mitigate brute-force and DoS bursts.
- **CORS (`CorsPolicy`):** Validates `Origin` against an explicit allowlist; rejects wildcard `*` when credentials are permitted.
- **CSRF (`CsrfProtector`):** Validates CSRF tokens on state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`).
- **SSRF (`SsrfGuard`):** Rejects outbound URLs targeting `localhost`, `127.0.0.1`, `169.254.169.254`, private RFC1918/ULA ranges, or non-`http`/`https` schemes.
- **Input Validation (`InputValidator`):** Enforces payload size limits, type/schema checks, and SQLi/XSS/path-traversal rejection.
