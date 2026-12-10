# API Debugging

`ApiDebugger` (`src/debugger/specialized.py`) diagnoses failures across `/api/v1/*` endpoints in `src/open_incursion/platform/server.py`.

## Common Failure Classes

- **Routing & Method Mismatches:** Unknown `/api/v1/...` paths or unsupported HTTP methods (`404`/`405`). Verify against `UrlConfig.api_prefix` and server route dispatch.
- **CORS / CSRF / Header Rejections:** Missing or mismatched `Origin`, invalid CSRF token on `POST`/`PUT`/`PATCH`/`DELETE`, or missing security headers (`build_security_headers`).
- **Rate Limiting (`429`):** `SlidingWindowRateLimiter` threshold exceeded for a client key.
- **Input Validation (`400`/`422`):** Malformed JSON, oversized payloads, or rejected SQLi/XSS/traversal patterns in `InputValidator`.
- **SSRF Blocks (`403`/`400`):** Outbound fetch targets blocked by `SsrfGuard` (loopback, link-local metadata, private IP ranges).

## Diagnostic Workflow

Invoke `POST /api/v1/debugger/diagnose` with the request method, path, status code, and sanitized headers/error message to obtain structured diagnosis and remediation steps.
