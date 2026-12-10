"""Deny-by-Default Authorization Engine (C02).

Enforces role-based permissions, ownership checks, and agent privilege
boundaries with zero implicit grants.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import FrozenSet, Optional, Set

from src.security.rbac_debugger.matrix import ROLE_PERMISSION_MATRIX, Permission


class AuthorizationError(PermissionError):
    """Raised when an authorization check denies access."""


@dataclass(frozen=True)
class AuthContext:
    """Authenticated actor context for authorization evaluation."""

    actor_id: str
    role: str
    tenant_id: str
    is_agent: bool = False
    is_suspended: bool = False
    delegated_by_role: Optional[str] = None
    scopes: FrozenSet[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class AuthzDecision:
    """Result of an authorization evaluation."""

    allowed: bool
    reason: str
    permission: str
    deny_by_default: bool = True


class AuthorizationEngine:
    """Strict deny-by-default RBAC authorization engine."""

    AGENT_FORBIDDEN_PERMISSIONS: FrozenSet[str] = frozenset({
        Permission.SECURITY_ADMIN.value,
        Permission.TENANT_ADMIN.value,
        Permission.ROLE_ASSIGN.value,
        Permission.APPROVE_OWN_WORK.value,
        Permission.SECRET_READ_RAW.value,
    })

    def __init__(self, matrix: Optional[dict[str, Set[str]]] = None):
        self._matrix = matrix if matrix is not None else ROLE_PERMISSION_MATRIX

    def authorize(
        self,
        ctx: Optional[AuthContext],
        permission: str,
        *,
        resource_tenant_id: Optional[str] = None,
        resource_owner_id: Optional[str] = None,
        require_ownership_for_roles: FrozenSet[str] = frozenset({"member", "viewer"}),
    ) -> AuthzDecision:
        """Evaluate whether `ctx` is permitted to perform `permission`."""
        if ctx is None or not ctx.actor_id or not ctx.role or not ctx.tenant_id:
            return AuthzDecision(False, "Anonymous or incomplete auth context denied by default.", permission)

        if ctx.is_suspended:
            return AuthzDecision(False, "Suspended actor denied.", permission)

        if resource_tenant_id is not None and ctx.tenant_id != resource_tenant_id and ctx.role != "superadmin":
            return AuthzDecision(
                False,
                f"Cross-tenant access denied: actor tenant '{ctx.tenant_id}' != resource tenant '{resource_tenant_id}'.",
                permission,
            )

        if "*" in permission:
            return AuthzDecision(False, "Wildcard permission requests are denied by default.", permission)

        role_perms = self._matrix.get(ctx.role)
        if not role_perms:
            return AuthzDecision(False, f"Unknown role '{ctx.role}' denied by default.", permission)

        if ctx.is_agent and permission in self.AGENT_FORBIDDEN_PERMISSIONS:
            return AuthzDecision(False, f"Agent blocked from privileged permission '{permission}'.", permission)

        if ctx.is_agent and ctx.delegated_by_role:
            delegator_perms = self._matrix.get(ctx.delegated_by_role, set())
            if permission not in delegator_perms:
                return AuthzDecision(
                    False,
                    f"Delegated agent cannot exceed delegator role '{ctx.delegated_by_role}' permissions.",
                    permission,
                )

        if permission not in role_perms:
            return AuthzDecision(False, f"Role '{ctx.role}' lacks permission '{permission}'.", permission)

        if (
            resource_owner_id is not None
            and ctx.role in require_ownership_for_roles
            and resource_owner_id != ctx.actor_id
            and not permission.endswith(":read_shared")
        ):
            return AuthzDecision(
                False,
                f"IDOR protection: actor '{ctx.actor_id}' does not own resource owned by '{resource_owner_id}'.",
                permission,
            )

        return AuthzDecision(True, "Authorized by role-permission matrix.", permission)

    def require(self, ctx: Optional[AuthContext], permission: str, **kwargs: object) -> AuthzDecision:
        """Like `authorize`, but raises `AuthorizationError` when denied."""
        decision = self.authorize(ctx, permission, **kwargs)  # type: ignore[arg-type]
        if not decision.allowed:
            raise AuthorizationError(decision.reason)
        return decision
