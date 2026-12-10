# RBAC Debugging

RBAC debugging is powered by `src/security/rbac_debugger/` (`RbacDebugger`, `AccessRequest`, `RbacDecision`, `ROLE_PERMISSION_MATRIX`) and surfaced via `GET /api/v1/security/rbac`.

## Capabilities

- **Deny-by-Default Evaluation (`RbacDebugger.check_access`):** Evaluates an `AccessRequest(principal, role, tenant_id, action, resource, resource_tenant_id)` and returns an explicit `RbacDecision` with `allowed`, `reason`, and `matched_rule`.
- **Matrix Inspection (`RbacDebugger.get_matrix`):** Exposes the authoritative `ROLE_PERMISSION_MATRIX` mapping roles to permitted actions/resources.
- **12 Adversarial Scenarios (`RbacDebugger.run_all_scenarios`):** Deterministically tests:
  - Vertical privilege escalation (e.g., viewer/operator attempting admin actions)
  - Horizontal IDOR (accessing another user's resource)
  - Cross-tenant access (`principal.tenant_id != resource_tenant_id`)
  - Agent capability bypasses (unprivileged/self-approval attempts)
  - Unknown/empty role or unauthenticated principal denials

## Troubleshooting Denials

1. Verify the caller's authenticated role and `tenant_id`.
2. Inspect `RbacDecision.reason` to distinguish missing role permission vs. tenant mismatch vs. agent guardrail denial.
3. Never weaken `ROLE_PERMISSION_MATRIX` to fix a test without verifying least-privilege invariants.
