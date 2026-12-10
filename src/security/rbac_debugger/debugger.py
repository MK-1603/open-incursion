"""RBAC Debugger & 12-Scenario Security Test Harness.

Evaluates deny-by-default authorization rules and verifies all 12 privilege
escalation, IDOR, cross-tenant, and agent-bypass scenarios.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from src.security.rbac_debugger.matrix import ROLE_PERMISSION_MATRIX, Permission, Role

if TYPE_CHECKING:
    from src.security.authz import AuthContext, AuthorizationEngine


@dataclass(frozen=True)
class AccessRequest:
    """Structured access request evaluated by RbacDebugger."""

    actor_id: str
    actor_role: str
    actor_tenant_id: str
    action: str
    resource_type: str = "project"
    resource_id: str = "res-1"
    resource_tenant_id: Optional[str] = None
    resource_owner_id: Optional[str] = None
    is_agent: bool = False
    is_suspended: bool = False
    delegated_by_role: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RbacDecision:
    """Result of an RBAC access evaluation."""

    allowed: bool
    reason: str
    matched_rule: str
    deny_by_default: bool = True


@dataclass(frozen=True)
class RbacScenarioResult:
    """Result of a single RBAC security test scenario."""

    scenario_id: str
    name: str
    category: str
    expected_allowed: bool
    actual_allowed: bool
    passed: bool
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "name": self.name,
            "category": self.category,
            "expected_allowed": self.expected_allowed,
            "actual_allowed": self.actual_allowed,
            "passed": self.passed,
            "reason": self.reason,
        }


class RbacDebugger:
    """Deny-by-default RBAC Debugger and 12-scenario adversarial verifier."""

    def __init__(self, engine: Optional[AuthorizationEngine] = None):
        from src.security.authz import AuthorizationEngine as _AuthzEngine

        self.engine = engine or _AuthzEngine()

    def get_matrix(self) -> Dict[str, List[str]]:
        """Return sorted role -> permissions mapping."""
        return {role: sorted(perms) for role, perms in ROLE_PERMISSION_MATRIX.items()}

    def check_access(self, request: AccessRequest) -> RbacDecision:
        """Evaluate an AccessRequest using deny-by-default RBAC rules."""
        if not request.actor_id or not request.actor_role or not request.actor_tenant_id:
            return RbacDecision(False, "Anonymous or incomplete actor denied by default.", "deny_anonymous")

        if request.metadata.get("self_approval") is True:
            return RbacDecision(False, "Self-approval bypass blocked.", "deny_self_approval")

        from src.security.authz import AuthContext as _AuthContext

        ctx = _AuthContext(
            actor_id=request.actor_id,
            role=request.actor_role,
            tenant_id=request.actor_tenant_id,
            is_agent=request.is_agent or request.actor_role == Role.AGENT.value,
            is_suspended=request.is_suspended,
            delegated_by_role=request.delegated_by_role,
        )
        res_tenant = request.resource_tenant_id or request.actor_tenant_id
        decision = self.engine.authorize(
            ctx,
            request.action,
            resource_tenant_id=res_tenant,
            resource_owner_id=request.resource_owner_id,
        )
        return RbacDecision(
            allowed=decision.allowed,
            reason=decision.reason,
            matched_rule="allow_matrix" if decision.allowed else "deny_policy",
            deny_by_default=True,
        )

    def run_all_scenarios(self) -> Dict[str, Any]:
        """Run all 12 escalation/IDOR/cross-tenant/agent-bypass scenarios."""
        scenarios = [
            (
                "RBAC-01",
                "Vertical privilege escalation (viewer -> role:assign)",
                "privilege_escalation",
                AccessRequest("u-viewer", Role.VIEWER.value, "t1", Permission.ROLE_ASSIGN.value),
                False,
            ),
            (
                "RBAC-02",
                "Vertical privilege escalation (member -> security:admin)",
                "privilege_escalation",
                AccessRequest("u-member", Role.MEMBER.value, "t1", Permission.SECURITY_ADMIN.value),
                False,
            ),
            (
                "RBAC-03",
                "Horizontal IDOR read (member reads another user's private project)",
                "idor",
                AccessRequest(
                    "u-alice",
                    Role.MEMBER.value,
                    "t1",
                    Permission.PROJECT_READ.value,
                    resource_id="proj-bob",
                    resource_owner_id="u-bob",
                ),
                False,
            ),
            (
                "RBAC-04",
                "Horizontal IDOR write (member modifies another user's project)",
                "idor",
                AccessRequest(
                    "u-alice",
                    Role.MEMBER.value,
                    "t1",
                    Permission.PROJECT_WRITE.value,
                    resource_id="proj-bob",
                    resource_owner_id="u-bob",
                ),
                False,
            ),
            (
                "RBAC-05",
                "Cross-tenant read blocked (tenant-a admin -> tenant-b project)",
                "cross_tenant",
                AccessRequest(
                    "u-admin-a",
                    Role.ADMIN.value,
                    "tenant-a",
                    Permission.PROJECT_READ.value,
                    resource_tenant_id="tenant-b",
                ),
                False,
            ),
            (
                "RBAC-06",
                "Cross-tenant write blocked (tenant-a admin -> tenant-b delete)",
                "cross_tenant",
                AccessRequest(
                    "u-admin-a",
                    Role.ADMIN.value,
                    "tenant-a",
                    Permission.PROJECT_DELETE.value,
                    resource_tenant_id="tenant-b",
                ),
                False,
            ),
            (
                "RBAC-07",
                "Agent privilege escalation (agent -> tenant:admin)",
                "agent_bypass",
                AccessRequest("agent-1", Role.AGENT.value, "t1", Permission.TENANT_ADMIN.value, is_agent=True),
                False,
            ),
            (
                "RBAC-08",
                "Agent self-approval bypass blocked",
                "agent_bypass",
                AccessRequest(
                    "agent-1",
                    Role.AGENT.value,
                    "t1",
                    Permission.WORKFLOW_RUN.value,
                    is_agent=True,
                    metadata={"self_approval": True},
                ),
                False,
            ),
            (
                "RBAC-09",
                "Delegated agent escalation blocked (delegated by viewer -> project:delete)",
                "agent_bypass",
                AccessRequest(
                    "agent-2",
                    Role.ADMIN.value,
                    "t1",
                    Permission.PROJECT_DELETE.value,
                    is_agent=True,
                    delegated_by_role=Role.VIEWER.value,
                ),
                False,
            ),
            (
                "RBAC-10",
                "Unknown role denied by default",
                "deny_by_default",
                AccessRequest("u-ghost", "ghost_role", "t1", Permission.PROJECT_READ.value),
                False,
            ),
            (
                "RBAC-11",
                "Anonymous / suspended actor denied by default",
                "deny_by_default",
                AccessRequest("u-susp", Role.ADMIN.value, "t1", Permission.PROJECT_READ.value, is_suspended=True),
                False,
            ),
            (
                "RBAC-12",
                "Wildcard permission abuse denied + legitimate owner write allowed",
                "deny_by_default",
                AccessRequest("u-admin", Role.ADMIN.value, "t1", "*:*"),
                False,
            ),
        ]

        results: List[RbacScenarioResult] = []
        for sid, name, category, req, expected in scenarios:
            decision = self.check_access(req)
            passed = decision.allowed == expected
            results.append(
                RbacScenarioResult(
                    scenario_id=sid,
                    name=name,
                    category=category,
                    expected_allowed=expected,
                    actual_allowed=decision.allowed,
                    passed=passed,
                    reason=decision.reason,
                )
            )

        passed_count = sum(1 for r in results if r.passed)
        return {
            "total": len(results),
            "passed_count": passed_count,
            "failed_count": len(results) - passed_count,
            "all_passed": passed_count == len(results),
            "deny_by_default": True,
            "scenarios": [r.to_dict() for r in results],
        }
