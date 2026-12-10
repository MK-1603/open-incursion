# Security Architecture (`src/openclone/security/`, `harness/security.py`, `harness/policy.py`)

- **Granular Permissions (`PermissionType`):** `READ`, `WRITE`, `EXECUTE`, `NETWORK`, `INSTALL`, `DEPLOY`, `ADMIN` enforced by `HarnessPolicyEnforcer`.
- **Execution Isolation (`HarnessSecurityPolicy`, `SandboxExecutor`):** Workspace path confinement, `shell=False` + `stdin=subprocess.DEVNULL`, shell metacharacter blocking, dangerous binary blocks without approval, and secret-bearing env stripping.
- **Secret Redaction & Scanning:** Multi-pass regex redaction (`workforce.redact`, `logging/redaction.py`), `tools/scan_secrets.py`, and 14 SHA-pinned analyzers in `security/scanners.lock.json`.
- **Network/WAF/DB Guards (`src/openclone/security/`):** `NetworkFirewall`, `WafInspector`, `DatabaseSecurityGuard`, `AgentSecurityGateway`, `SecurityMonitor`.
