"""Database Security & Row-Level Security (RLS) Guard (C04).

Prevents SQL injection, enforces parameterized queries, validates table names
against an allowlist, and requires tenant_id RLS predicates on tenant tables.
"""
from __future__ import annotations

import re
from typing import Iterable, Optional, Set, Tuple


class DatabaseSecurityError(PermissionError):
    """Raised when a database query violates security or RLS policy."""


class DatabaseRlsGuard:
    """Enforces parameterized SQL, table allowlisting, and tenant RLS predicates."""

    _DANGEROUS_SQL_PATTERNS = (
        re.compile(r";\s*(DROP|ALTER|TRUNCATE|DELETE|INSERT|UPDATE|EXEC|CREATE)\b", re.IGNORECASE),
        re.compile(r"\bUNION\s+(ALL\s+)?SELECT\b", re.IGNORECASE),
        re.compile(r"(--|/\*|\*/)"),
        re.compile(r"\bOR\s+1\s*=\s*1\b", re.IGNORECASE),
        re.compile(r"\bSLEEP\s*\(|\bWAITFOR\s+DELAY\b|\bPG_SLEEP\s*\(", re.IGNORECASE),
    )

    _IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]{0,63}$")

    def __init__(
        self,
        allowed_tables: Optional[Iterable[str]] = None,
        tenant_scoped_tables: Optional[Iterable[str]] = None,
    ):
        self.allowed_tables: Set[str] = set(
            allowed_tables or {"users", "projects", "workflows", "audit_logs", "sessions", "api_keys"}
        )
        self.tenant_scoped_tables: Set[str] = set(
            tenant_scoped_tables or {"projects", "workflows", "audit_logs", "sessions", "api_keys"}
        )

    def validate_identifier(self, name: str) -> str:
        """Validate a SQL identifier (table or column) against strict rules."""
        if not name or not self._IDENTIFIER_RE.match(name):
            raise DatabaseSecurityError(f"Unsafe SQL identifier: {name!r}")
        return name

    def validate_table(self, table: str) -> str:
        """Ensure table name is a valid identifier and in the allowlist."""
        self.validate_identifier(table)
        if table not in self.allowed_tables:
            raise DatabaseSecurityError(f"Table {table!r} is not in the security allowlist.")
        return table

    def inspect_query(
        self,
        sql: str,
        params: Optional[Tuple[object, ...]] = None,
        *,
        tenant_id: Optional[str] = None,
        table: Optional[str] = None,
    ) -> None:
        """Validate query safety, parameterization, and RLS tenant predicate."""
        if not sql or not sql.strip():
            raise DatabaseSecurityError("Empty SQL query rejected.")
        for pattern in self._DANGEROUS_SQL_PATTERNS:
            if pattern.search(sql):
                raise DatabaseSecurityError("Potential SQL injection pattern detected.")
        if params is None:
            raise DatabaseSecurityError("Unparameterized query rejected; pass explicit params tuple.")
        if table is not None:
            self.validate_table(table)
            if table in self.tenant_scoped_tables:
                if not tenant_id:
                    raise DatabaseSecurityError(f"RLS violation: tenant_id required for table {table!r}.")
                if not re.search(r"\btenant_id\s*=\s*(\?|%s|:\w+)", sql, re.IGNORECASE):
                    raise DatabaseSecurityError(
                        f"RLS violation: query on {table!r} must include parameterized tenant_id predicate."
                    )
