# Security Incident Response

## Detection & Monitoring

`src/security/monitoring.py` (`SecurityMonitor`) and `src/security/audit_logger.py` (`SecurityAuditLogger`) record authentication failures, rate-limit violations, RBAC denials, SSRF/SQLi blocks, and webhook signature failures with `[REDACTED]` secret masking.

## Response Workflow

1. **Triage & Containment:** Review `GET /api/v1/security/overview` and audit logs. Revoke compromised sessions (`SessionManager`) and rotate affected environment secrets (`SecretManager`).
2. **Root Cause & Diagnostics:** Use `MasterDebugger` / `SecurityDebugger` / `RbacDebugger` to reproduce the failure safely and trace the root cause across modules.
3. **Controlled Remediation:** Generate a patch proposal; require explicit human approval before applying destructive or production-impacting changes.
4. **Regression Verification:** Run `RegressionVerificationEngine` and full `pytest` suites to prove the vulnerability is closed before marking the incident resolved.
5. **Disclosure:** Follow `SECURITY.md` reporting channels; never commit exploit secrets or real credentials into test fixtures or logs.
