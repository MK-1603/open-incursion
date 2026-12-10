"""Credential management, policy enforcement, and redacted audit logging."""

from __future__ import annotations

import os
import re
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum, IntEnum
from typing import Any, Mapping, Sequence


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class PermissionLevel(IntEnum):
    """Least-privilege permission hierarchy per Doc 04."""

    NONE = 0
    READ_METADATA = 10
    READ_CONTENT = 20
    CREATE_DRAFT = 30
    UPDATE_DRAFT = 40
    APPROVE = 50
    ADMINISTER_CONNECTION = 60


class DataClassification(str, Enum):
    """Project data classification levels per Doc 12."""

    PUBLIC = "PUBLIC"
    INTERNAL = "INTERNAL"
    CONFIDENTIAL = "CONFIDENTIAL"
    RESTRICTED = "RESTRICTED"


class CredentialStatus(str, Enum):
    """Credential lifecycle states per Doc 04."""

    CREATED = "CREATED"
    ACTIVE = "ACTIVE"
    REFRESHED = "REFRESHED"
    EXPIRING = "EXPIRING"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"


@dataclass
class CredentialRecord:
    """Metadata-only credential record; never stores raw secret values."""

    credential_id: str
    owner_type: str
    owner_id: str
    provider_id: str
    env_var: str
    secret_reference: str
    scopes: tuple[str, ...] = field(default_factory=tuple)
    created_at: str = field(default_factory=_utc_now_iso)
    expires_at: str | None = None
    status: CredentialStatus = CredentialStatus.CREATED

    def to_dict(self) -> dict[str, Any]:
        """Return safe metadata dictionary without any secret value."""
        return {
            "credential_id": self.credential_id,
            "owner_type": self.owner_type,
            "owner_id": self.owner_id,
            "provider_id": self.provider_id,
            "env_var": self.env_var,
            "secret_reference": self.secret_reference,
            "scopes": list(self.scopes),
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "status": self.status.value,
        }


_SECRET_PATTERN_RES: tuple[re.Pattern[str], ...] = (
    re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"\b(sk-[A-Za-z0-9\-_]{8,})\b"),
    re.compile(r"\b(ghp_[A-Za-z0-9]{8,})\b"),
    re.compile(r"\b(github_pat_[A-Za-z0-9_]{8,})\b"),
    re.compile(r"\b(AIza[0-9A-Za-z\-_]{12,})\b"),
)

_SENSITIVE_FIELD_NAMES: frozenset[str] = frozenset(
    {
        "secret",
        "token",
        "access_token",
        "refresh_token",
        "api_key",
        "apikey",
        "password",
        "authorization",
        "credential",
        "private_key",
    }
)


class CredentialManager:
    """Manages credential references backed strictly by environment variables."""

    def __init__(self) -> None:
        self._records: dict[str, CredentialRecord] = {}
        self._provider_index: dict[str, str] = {}

    def register_credential(
        self,
        *,
        provider_id: str,
        env_var: str,
        owner_type: str = "user",
        owner_id: str = "default",
        scopes: Sequence[str] = (),
        credential_id: str | None = None,
        expires_at: str | None = None,
    ) -> CredentialRecord:
        """Register an env-var-backed credential reference without storing the secret."""
        if not env_var or not re.match(r"^[A-Z_][A-Z0-9_]*$", env_var):
            raise ValueError(f"Invalid environment variable name: {env_var!r}")
        cid = credential_id or f"cred_{provider_id}_{uuid.uuid4().hex[:8]}"
        is_present = bool(os.environ.get(env_var, "").strip())
        status = CredentialStatus.ACTIVE if is_present else CredentialStatus.CREATED
        record = CredentialRecord(
            credential_id=cid,
            owner_type=owner_type,
            owner_id=owner_id,
            provider_id=provider_id,
            env_var=env_var,
            secret_reference=f"env://{env_var}",
            scopes=tuple(scopes),
            expires_at=expires_at,
            status=status,
        )
        self._records[cid] = record
        self._provider_index[provider_id] = cid
        return record

    def get_record(self, identifier: str) -> CredentialRecord | None:
        """Look up a credential record by credential_id or provider_id."""
        if identifier in self._records:
            return self._records[identifier]
        cid = self._provider_index.get(identifier)
        return self._records.get(cid) if cid else None

    def list_records(self) -> list[dict[str, Any]]:
        """Return metadata-only records; never includes secret values."""
        return [rec.to_dict() for rec in self._records.values()]

    def has_credential(self, identifier: str) -> bool:
        """Return True only if the credential exists, is not revoked/expired, and env var is set."""
        rec = self.get_record(identifier)
        if rec is None:
            # Allow direct env var check if caller passed an env var name not yet registered.
            return bool(os.environ.get(identifier, "").strip())
        if rec.status in {CredentialStatus.REVOKED, CredentialStatus.EXPIRED}:
            return False
        if rec.expires_at:
            try:
                if datetime.fromisoformat(rec.expires_at) <= datetime.now(timezone.utc):
                    rec.status = CredentialStatus.EXPIRED
                    return False
            except ValueError:
                pass
        present = bool(os.environ.get(rec.env_var, "").strip())
        if present and rec.status == CredentialStatus.CREATED:
            rec.status = CredentialStatus.ACTIVE
        return present

    def resolve_secret(self, identifier: str) -> str | None:
        """Resolve secret from os.environ for internal transport use only."""
        rec = self.get_record(identifier)
        if rec is None:
            return None
        if rec.status in {CredentialStatus.REVOKED, CredentialStatus.EXPIRED}:
            return None
        val = os.environ.get(rec.env_var, "").strip()
        return val or None

    def revoke_credential(self, identifier: str) -> bool:
        """Revoke a registered credential so all subsequent operations are blocked."""
        rec = self.get_record(identifier)
        if rec is None:
            return False
        rec.status = CredentialStatus.REVOKED
        return True

    def known_secret_values(self) -> list[str]:
        """Return non-empty env secret values currently referenced, for redaction only."""
        secrets: list[str] = []
        for rec in self._records.values():
            val = os.environ.get(rec.env_var, "").strip()
            if val:
                secrets.append(val)
        return secrets

    def redact_text(self, text: str) -> str:
        """Scrub known environment secrets and common token patterns from text."""
        if not text:
            return text
        redacted = text
        for secret in self.known_secret_values():
            if secret in redacted:
                redacted = redacted.replace(secret, "[REDACTED]")
        for pattern in _SECRET_PATTERN_RES:
            redacted = pattern.sub(
                lambda m: f"{m.group(1)}[REDACTED]" if m.lastindex and m.group(1).lower().startswith("bearer") else "[REDACTED]",
                redacted,
            )
        return redacted

    def redact_mapping(self, data: Mapping[str, Any]) -> dict[str, Any]:
        """Return a deep-redacted copy of a mapping safe for logging."""
        sanitized: dict[str, Any] = {}
        for key, value in data.items():
            if str(key).strip().lower() in _SENSITIVE_FIELD_NAMES:
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, Mapping):
                sanitized[key] = self.redact_mapping(value)
            elif isinstance(value, str):
                sanitized[key] = self.redact_text(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    self.redact_mapping(item)
                    if isinstance(item, Mapping)
                    else (self.redact_text(item) if isinstance(item, str) else item)
                    for item in value
                ]
            else:
                sanitized[key] = value
        return sanitized


@dataclass(frozen=True)
class AuditEvent:
    """Safe, redacted audit record per Doc 12."""

    event_id: str
    timestamp: str
    actor: str
    project_id: str
    connection_id: str | None
    capability_id: str | None
    operation: str
    decision: str
    status: str
    correlation_id: str
    artifact_refs: tuple[str, ...] = field(default_factory=tuple)
    diagnostic_code: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["artifact_refs"] = list(self.artifact_refs)
        return data


class AuditLogger:
    """In-memory redacted audit log for MCP and policy events."""

    def __init__(self, credential_manager: CredentialManager | None = None) -> None:
        self._credential_manager = credential_manager or CredentialManager()
        self._events: list[AuditEvent] = []

    def log(
        self,
        *,
        actor: str,
        project_id: str,
        operation: str,
        decision: str,
        status: str,
        connection_id: str | None = None,
        capability_id: str | None = None,
        correlation_id: str | None = None,
        artifact_refs: Sequence[str] = (),
        diagnostic_code: str | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> AuditEvent:
        """Record an audit event with automatic secret redaction."""
        safe_details = self._credential_manager.redact_mapping(details or {})
        event = AuditEvent(
            event_id=f"aud_{uuid.uuid4().hex[:12]}",
            timestamp=_utc_now_iso(),
            actor=actor,
            project_id=project_id,
            connection_id=connection_id,
            capability_id=capability_id,
            operation=operation,
            decision=decision,
            status=status,
            correlation_id=correlation_id or f"corr_{uuid.uuid4().hex[:10]}",
            artifact_refs=tuple(artifact_refs),
            diagnostic_code=diagnostic_code,
            details=safe_details,
        )
        self._events.append(event)
        return event

    def query(
        self,
        *,
        project_id: str | None = None,
        connection_id: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Query recorded audit events safely."""
        results = self._events
        if project_id is not None:
            results = [e for e in results if e.project_id == project_id]
        if connection_id is not None:
            results = [e for e in results if e.connection_id == connection_id]
        return [e.to_dict() for e in results[-limit:]]


@dataclass(frozen=True)
class PolicyDecision:
    """Result of a PolicyEngine authorization evaluation."""

    allowed: bool
    reason: str
    required_permission: PermissionLevel
    data_classification: DataClassification
    diagnostic_code: str


_FORBIDDEN_WRITE_OPERATIONS: frozenset[str] = frozenset(
    {
        "write_file",
        "delete_file",
        "mutate_code",
        "execute_shell",
        "deploy",
        "merge_pr",
        "push_branch",
        "drop_table",
    }
)


class PolicyEngine:
    """Enforces planning-only boundaries, project isolation, and least-privilege permissions."""

    def __init__(self, audit_logger: AuditLogger | None = None) -> None:
        self._audit = audit_logger or AuditLogger()

    def evaluate(
        self,
        *,
        actor: str,
        project_id: str,
        operation: str,
        required_permission: PermissionLevel = PermissionLevel.READ_CONTENT,
        granted_permission: PermissionLevel = PermissionLevel.READ_CONTENT,
        data_classification: DataClassification = DataClassification.INTERNAL,
        allowed_classifications: Sequence[DataClassification] = (
            DataClassification.PUBLIC,
            DataClassification.INTERNAL,
        ),
        authorized_projects: Sequence[str] | None = None,
        connection_id: str | None = None,
        capability_id: str | None = None,
        correlation_id: str | None = None,
    ) -> PolicyDecision:
        """Evaluate whether actor may perform operation on project_id."""
        op_lower = operation.strip().lower()

        if not actor or not project_id:
            decision = PolicyDecision(
                allowed=False,
                reason="Actor and project_id are required",
                required_permission=required_permission,
                data_classification=data_classification,
                diagnostic_code="MISSING_IDENTITY_OR_PROJECT",
            )
        elif op_lower in _FORBIDDEN_WRITE_OPERATIONS:
            decision = PolicyDecision(
                allowed=False,
                reason=f"Operation {operation!r} violates Open Incursion planning-only boundary",
                required_permission=required_permission,
                data_classification=data_classification,
                diagnostic_code="PLANNING_ONLY_BOUNDARY",
            )
        elif authorized_projects is not None and project_id not in authorized_projects:
            decision = PolicyDecision(
                allowed=False,
                reason=f"Actor {actor!r} is not authorized for project {project_id!r}",
                required_permission=required_permission,
                data_classification=data_classification,
                diagnostic_code="PROJECT_ISOLATION_DENIED",
            )
        elif granted_permission < required_permission:
            decision = PolicyDecision(
                allowed=False,
                reason=(
                    f"Insufficient permission: granted {granted_permission.name}, "
                    f"requires {required_permission.name}"
                ),
                required_permission=required_permission,
                data_classification=data_classification,
                diagnostic_code="INSUFFICIENT_PERMISSION",
            )
        elif data_classification not in allowed_classifications:
            decision = PolicyDecision(
                allowed=False,
                reason=f"Data classification {data_classification.value} not permitted for this target",
                required_permission=required_permission,
                data_classification=data_classification,
                diagnostic_code="DATA_CLASSIFICATION_BLOCKED",
            )
        else:
            decision = PolicyDecision(
                allowed=True,
                reason="Authorized",
                required_permission=required_permission,
                data_classification=data_classification,
                diagnostic_code="OK",
            )

        self._audit.log(
            actor=actor,
            project_id=project_id,
            connection_id=connection_id,
            capability_id=capability_id,
            operation=operation,
            decision="ALLOW" if decision.allowed else "DENY",
            status="AUTHORIZED" if decision.allowed else "BLOCKED",
            correlation_id=correlation_id,
            diagnostic_code=decision.diagnostic_code,
            details={"reason": decision.reason, "classification": data_classification.value},
        )
        return decision
