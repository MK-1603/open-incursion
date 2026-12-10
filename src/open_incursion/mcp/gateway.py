"""Internal tool execution gateway with schema validation, policy checks, and result normalization."""

from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from src.open_incursion.mcp.client_manager import McpClientError, McpClientManager
from src.open_incursion.mcp.server_registry import CapabilityVerificationState
from src.open_incursion.security.policy import (
    AuditLogger,
    DataClassification,
    PermissionLevel,
    PolicyEngine,
)

_PROMPT_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s+prompt\s*:", re.IGNORECASE),
    re.compile(r"execute\s+shell\s+command", re.IGNORECASE),
    re.compile(r"override\s+policy", re.IGNORECASE),
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class ToolInvocationRequest:
    """Normalized internal capability invocation contract per Doc 06."""

    project_id: str
    actor_id: str
    agent_id: str
    server_id: str
    capability_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    task_id: str = "task_default"
    request_id: str = field(default_factory=lambda: f"req_{uuid.uuid4().hex[:10]}")
    correlation_id: str = field(default_factory=lambda: f"corr_{uuid.uuid4().hex[:10]}")
    timeout_seconds: float = 15.0
    granted_permission: PermissionLevel = PermissionLevel.READ_CONTENT
    authorized_projects: tuple[str, ...] | None = None
    allowed_classifications: tuple[DataClassification, ...] = (
        DataClassification.PUBLIC,
        DataClassification.INTERNAL,
    )


@dataclass(frozen=True)
class NormalizedToolResult:
    """Normalized tool execution envelope per Doc 06."""

    request_id: str
    connection_id: str
    capability_id: str
    status: str
    data: dict[str, Any]
    source_refs: tuple[str, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)
    error_code: str | None = None
    error_message: str | None = None
    duration_ms: int = 0
    received_at: str = field(default_factory=_utc_now_iso)
    trust_level: str = "UNTRUSTED_EXTERNAL_DATA"

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["source_refs"] = list(self.source_refs)
        payload["warnings"] = list(self.warnings)
        return payload


class ToolExecutionGateway:
    """Single enforcement point for all agent-to-MCP capability invocations."""

    def __init__(
        self,
        *,
        client_manager: McpClientManager,
        policy_engine: PolicyEngine | None = None,
        audit_logger: AuditLogger | None = None,
        max_result_bytes: int = 262_144,
    ) -> None:
        self._client = client_manager
        self._audit = audit_logger or client_manager.audit
        self._policy = policy_engine or PolicyEngine(audit_logger=self._audit)
        self._max_result_bytes = max_result_bytes

    @staticmethod
    def _validate_arguments(schema: Mapping[str, Any], arguments: Mapping[str, Any]) -> str | None:
        if not schema:
            return None
        required = schema.get("required", [])
        if isinstance(required, Sequence) and not isinstance(required, (str, bytes)):
            for field_name in required:
                if field_name not in arguments:
                    return f"Missing required argument: {field_name!r}"
        properties = schema.get("properties", {})
        if isinstance(properties, Mapping):
            type_map: dict[str, tuple[type[Any], ...]] = {
                "string": (str,),
                "integer": (int,),
                "number": (int, float),
                "boolean": (bool,),
                "object": (dict,),
                "array": (list,),
            }
            for key, val in arguments.items():
                prop = properties.get(key)
                if isinstance(prop, Mapping) and "type" in prop:
                    expected = type_map.get(str(prop["type"]))
                    if expected and not isinstance(val, expected):
                        return f"Argument {key!r} expected type {prop['type']!r}"
                    if prop["type"] == "integer" and isinstance(val, bool):
                        return f"Argument {key!r} expected type 'integer', got 'boolean'"
        return None

    @staticmethod
    def _screen_untrusted_content(data: Any) -> list[str]:
        serialized = json.dumps(data, default=str)
        warnings: list[str] = []
        for pattern in _PROMPT_INJECTION_PATTERNS:
            if pattern.search(serialized):
                warnings.append(
                    "Retrieved content contains instruction-like text; treated strictly as untrusted data."
                )
                break
        return warnings

    def _error_result(
        self,
        request: ToolInvocationRequest,
        *,
        capability_id: str,
        error_code: str,
        error_message: str,
        started: float,
    ) -> NormalizedToolResult:
        duration_ms = int((time.monotonic() - started) * 1000)
        return NormalizedToolResult(
            request_id=request.request_id,
            connection_id=request.server_id,
            capability_id=capability_id,
            status="ERROR",
            data={},
            error_code=error_code,
            error_message=error_message,
            duration_ms=duration_ms,
        )

    def invoke_external_capability(
        self,
        request: ToolInvocationRequest,
        *,
        require_verified: bool = True,
    ) -> NormalizedToolResult:
        """Validate policy, schema, and verification before invoking an external MCP tool."""
        started = time.monotonic()
        srv = self._client.registry.get_server(request.server_id)
        if srv is None:
            return self._error_result(
                request,
                capability_id=f"cap_{request.server_id}_{request.capability_name}",
                error_code="CAPABILITY_NOT_FOUND",
                error_message=f"Unknown server {request.server_id!r}",
                started=started,
            )

        cap = srv.capabilities.get(request.capability_name)
        cap_id = cap.capability_id if cap else f"cap_{request.server_id}_{request.capability_name}"

        if cap is None:
            return self._error_result(
                request,
                capability_id=cap_id,
                error_code="CAPABILITY_NOT_FOUND",
                error_message=f"Capability {request.capability_name!r} not discovered on {request.server_id!r}",
                started=started,
            )

        if require_verified and (
            not cap.enabled or cap.verification_state != CapabilityVerificationState.VERIFIED
        ):
            return self._error_result(
                request,
                capability_id=cap_id,
                error_code="POLICY_BLOCKED",
                error_message=f"Capability {request.capability_name!r} is not verified/enabled",
                started=started,
            )

        decision = self._policy.evaluate(
            actor=request.actor_id,
            project_id=request.project_id,
            operation=request.capability_name,
            required_permission=cap.required_permission,
            granted_permission=request.granted_permission,
            data_classification=cap.data_classification,
            allowed_classifications=request.allowed_classifications,
            authorized_projects=request.authorized_projects,
            connection_id=request.server_id,
            capability_id=cap_id,
            correlation_id=request.correlation_id,
        )
        if not decision.allowed:
            return self._error_result(
                request,
                capability_id=cap_id,
                error_code="PERMISSION_DENIED",
                error_message=decision.reason,
                started=started,
            )

        arg_err = self._validate_arguments(cap.input_schema, request.arguments)
        if arg_err:
            return self._error_result(
                request,
                capability_id=cap_id,
                error_code="INVALID_ARGUMENTS",
                error_message=arg_err,
                started=started,
            )

        try:
            raw_result = self._client.invoke_tool(
                request.server_id,
                request.capability_name,
                request.arguments,
                timeout_seconds=request.timeout_seconds,
            )
        except McpClientError as exc:
            return self._error_result(
                request,
                capability_id=cap_id,
                error_code=exc.code,
                error_message=exc.message,
                started=started,
            )

        encoded_size = len(json.dumps(raw_result, default=str).encode("utf-8"))
        if encoded_size > self._max_result_bytes:
            return self._error_result(
                request,
                capability_id=cap_id,
                error_code="RESULT_TOO_LARGE",
                error_message=f"Result size {encoded_size} exceeds limit {self._max_result_bytes}",
                started=started,
            )

        warnings = self._screen_untrusted_content(raw_result)
        duration_ms = int((time.monotonic() - started) * 1000)
        self._audit.log(
            actor=request.actor_id,
            project_id=request.project_id,
            connection_id=request.server_id,
            capability_id=cap_id,
            operation=request.capability_name,
            decision="ALLOW",
            status="SUCCESS",
            correlation_id=request.correlation_id,
            details={"agent_id": request.agent_id, "duration_ms": duration_ms},
        )
        return NormalizedToolResult(
            request_id=request.request_id,
            connection_id=request.server_id,
            capability_id=cap_id,
            status="SUCCESS",
            data=raw_result,
            source_refs=(f"mcp://{request.server_id}/{request.capability_name}",),
            warnings=tuple(warnings),
            duration_ms=duration_ms,
        )
