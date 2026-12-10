# Testing

Open Incursion uses `pytest` (`>= 7.0`), configured in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

## Running the Test Suite

Run all tests:

```bash
python -m pytest
```

Run with verbose output:

```bash
python -m pytest -v
```

Run a specific test module:

```bash
python -m pytest tests/test_platform_integration.py -v
python -m pytest tests/test_security_and_debugger.py -v
```

## Test Coverage Areas

- **`tests/test_platform_integration.py`**:
  - `UrlConfig` route resolution, open-redirect rejection, and query-string credential blocking
  - `CredentialManager` environment-only secret references and `AuditLogger` redaction
  - `McpServerRegistry` truthful connection statuses and `ToolExecutionGateway` validation
  - `PlanningEngine` planning-only boundary enforcement (`PlanningBoundaryError`)
  - `MemoryEngine` secret rejection (`SecretRejectedError`), versioning, and conflict detection
  - `IndependentReviewEngine` `ReviewPacket` isolation and `NOT_PERFORMED_NO_ISOLATION` guard
  - `PlatformServer` HTTP/REST/SSE endpoints on ephemeral port `0`
- **`tests/test_security_and_debugger.py`**:
  - All 19 SaaS security controls (`SecurityReviewEngine.evaluate_all_controls()`)
  - Rate limiting, CORS/CSRF/SSRF guards, input validation, file security, webhook verification, and security headers
  - `RbacDebugger` matrix and scenario verification
  - `MasterDebugger` 15-component diagnostics, `RootCauseAnalyzer`, and `RegressionVerificationEngine`
  - Security and debugger REST endpoints (`/api/v1/security/*`, `/api/v1/debugger/*`)

## Bytecode Check

Before submitting changes, also verify clean compilation across `src/`:

```bash
python -m compileall -q src
```
