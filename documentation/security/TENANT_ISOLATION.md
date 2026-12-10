# Tenant Isolation

## Overview

Multi-tenant isolation is enforced by `src/security/tenant_isolation.py` (`TenantIsolationGuard`) in coordination with `AuthorizationEngine` and `DatabaseRlsGuard`.

## Isolation Guarantees

1. **Mandatory Tenant Context:** Every tenant-scoped request must carry a validated `tenant_id` bound to the authenticated session/principal.
2. **Cross-Tenant Rejection:** Requests where `principal.tenant_id != resource.tenant_id` are immediately denied and logged via `SecurityAuditLogger` and `SecurityMonitor`, unless explicitly authorized by a tightly audited platform-level break-glass policy.
3. **Cache & Memory Partitioning:** Tenant identifiers are included in lookup keys and memory/session boundaries so one tenant's context cannot leak into another tenant's agent session or API response.
4. **Testing:** Cross-tenant access attempts are explicitly covered in `RbacDebugger.run_all_scenarios()` and `tests/test_security_and_debugger.py`.
