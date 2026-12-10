# Authorization (RBAC & Deny-by-Default)

## Policy Model

Authorization is enforced by `src/security/authz.py` (`AuthorizationEngine`) and audited by `src/security/rbac_debugger/debugger.py` (`RbacDebugger`).

- **Deny-by-Default:** Every `AccessRequest` is denied unless an explicit rule in `ROLE_PERMISSION_MATRIX` (`src/security/rbac_debugger/matrix.py`) grants the requested action on the target resource.
- **Least Privilege:** Roles (e.g., viewer, operator, developer, admin, agent) are scoped to minimal required actions.
- **Agent Execution Boundaries:** Autonomous agents cannot self-escalate privileges, approve their own security reviews, or bypass human approval gates for destructive/production actions.

## Verification

`RbacDebugger.run_all_scenarios()` executes 12 adversarial authorization scenarios covering:
- Vertical privilege escalation
- Horizontal IDOR (Insecure Direct Object Reference)
- Cross-tenant resource access
- Agent capability bypass attempts
- Missing/invalid role or unauthenticated principal handling
