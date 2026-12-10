"""Role-Permission Matrix for Deny-by-Default RBAC.

Defines explicit roles, granular permissions, and the authoritative
ROLE_PERMISSION_MATRIX with zero wildcard grants.
"""
from __future__ import annotations

from enum import Enum
from typing import Dict, Set


class Role(str, Enum):
    """Canonical platform roles."""

    VIEWER = "viewer"
    MEMBER = "member"
    ADMIN = "admin"
    SECURITY_AUDITOR = "security_auditor"
    AGENT = "agent"
    SUPERADMIN = "superadmin"


class Permission(str, Enum):
    """Granular resource:action permissions."""

    PROJECT_READ = "project:read"
    PROJECT_WRITE = "project:write"
    PROJECT_DELETE = "project:delete"
    WORKFLOW_RUN = "workflow:run"
    SECURITY_READ = "security:read"
    SECURITY_ADMIN = "security:admin"
    AUDIT_READ = "audit:read"
    TENANT_ADMIN = "tenant:admin"
    ROLE_ASSIGN = "role:assign"
    AGENT_EXECUTE = "agent:execute"
    APPROVE_OWN_WORK = "review:approve_own"
    SECRET_READ_RAW = "secret:read_raw"


ROLE_PERMISSION_MATRIX: Dict[str, Set[str]] = {
    Role.VIEWER.value: {
        Permission.PROJECT_READ.value,
    },
    Role.MEMBER.value: {
        Permission.PROJECT_READ.value,
        Permission.PROJECT_WRITE.value,
        Permission.WORKFLOW_RUN.value,
    },
    Role.ADMIN.value: {
        Permission.PROJECT_READ.value,
        Permission.PROJECT_WRITE.value,
        Permission.PROJECT_DELETE.value,
        Permission.WORKFLOW_RUN.value,
        Permission.SECURITY_READ.value,
        Permission.AUDIT_READ.value,
        Permission.TENANT_ADMIN.value,
        Permission.ROLE_ASSIGN.value,
    },
    Role.SECURITY_AUDITOR.value: {
        Permission.PROJECT_READ.value,
        Permission.SECURITY_READ.value,
        Permission.AUDIT_READ.value,
    },
    Role.AGENT.value: {
        Permission.PROJECT_READ.value,
        Permission.WORKFLOW_RUN.value,
        Permission.AGENT_EXECUTE.value,
    },
    Role.SUPERADMIN.value: {
        Permission.PROJECT_READ.value,
        Permission.PROJECT_WRITE.value,
        Permission.PROJECT_DELETE.value,
        Permission.WORKFLOW_RUN.value,
        Permission.SECURITY_READ.value,
        Permission.SECURITY_ADMIN.value,
        Permission.AUDIT_READ.value,
        Permission.TENANT_ADMIN.value,
        Permission.ROLE_ASSIGN.value,
    },
}


def get_role_permissions(role: str) -> Set[str]:
    """Return a copy of the permissions granted to `role` (empty set if unknown)."""
    return set(ROLE_PERMISSION_MATRIX.get(role, set()))
