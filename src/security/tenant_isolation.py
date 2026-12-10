"""Multi-Tenant Isolation Guard (C03).

Enforces strict tenant context boundaries, prevents cross-tenant data leakage,
and scopes storage/cache keys by validated tenant_id.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional


class TenantIsolationError(PermissionError):
    """Raised when a cross-tenant boundary violation is detected."""


_VALID_TENANT_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{1,62}$")


@dataclass(frozen=True)
class TenantContext:
    """Validated tenant execution context."""

    tenant_id: str
    actor_id: str
    allow_cross_tenant: bool = False


class TenantIsolationGuard:
    """Enforces tenant-scoped access and isolation."""

    @staticmethod
    def validate_tenant_id(tenant_id: str) -> str:
        """Ensure tenant_id is non-empty and free of path/delimiter injection."""
        if not tenant_id or not _VALID_TENANT_RE.match(tenant_id):
            raise TenantIsolationError("Invalid tenant_id format.")
        return tenant_id

    @classmethod
    def assert_same_tenant(cls, ctx: TenantContext, resource_tenant_id: str) -> None:
        """Block access if resource_tenant_id does not match ctx.tenant_id."""
        cls.validate_tenant_id(ctx.tenant_id)
        cls.validate_tenant_id(resource_tenant_id)
        if ctx.tenant_id != resource_tenant_id and not ctx.allow_cross_tenant:
            raise TenantIsolationError(
                f"Cross-tenant access denied: context={ctx.tenant_id}, resource={resource_tenant_id}"
            )

    @classmethod
    def scoped_key(cls, ctx: TenantContext, namespace: str, key: str) -> str:
        """Build a tenant-prefixed key that cannot collide across tenants."""
        cls.validate_tenant_id(ctx.tenant_id)
        clean_ns = re.sub(r"[^a-zA-Z0-9_-]", "", namespace)
        clean_key = re.sub(r"[^a-zA-Z0-9_.:-]", "", key)
        if not clean_ns or not clean_key:
            raise TenantIsolationError("Namespace and key must be non-empty.")
        return f"tenant:{ctx.tenant_id}:{clean_ns}:{clean_key}"

    @classmethod
    def filter_records(
        cls,
        ctx: TenantContext,
        records: Iterable[Dict[str, Any]],
        tenant_field: str = "tenant_id",
    ) -> List[Dict[str, Any]]:
        """Filter records strictly to those belonging to ctx.tenant_id."""
        cls.validate_tenant_id(ctx.tenant_id)
        return [
            dict(r)
            for r in records
            if r.get(tenant_field) == ctx.tenant_id
        ]
