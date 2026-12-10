"""MCP server registry, capability metadata, and truthful connection statuses."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping, Sequence

from src.open_incursion.config.urls import UrlConfig
from src.open_incursion.security.policy import (
    CredentialManager,
    DataClassification,
    PermissionLevel,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class McpConnectionStatus(str, Enum):
    """Truthful MCP connection status vocabulary."""

    NOT_CONFIGURED = "Not configured"
    CONFIGURED = "Configured"
    AUTHENTICATION_REQUIRED = "Authentication required"
    CONNECTED = "Connected"
    OPERATIONAL = "Operational"
    DEGRADED = "Degraded"
    FAILED = "Failed"


class McpTransport(str, Enum):
    """Supported MCP transport types."""

    STREAMABLE_HTTP = "streamable_http"
    SSE = "sse"
    STDIO = "stdio"
    IN_MEMORY = "in_memory"


class CapabilityVerificationState(str, Enum):
    """Capability verification lifecycle per Doc 05."""

    DISCOVERED = "DISCOVERED"
    SCHEMA_VALID = "SCHEMA_VALID"
    TESTED = "TESTED"
    VERIFIED = "VERIFIED"
    LIMITED = "LIMITED"
    UNSUPPORTED = "UNSUPPORTED"
    FAILED = "FAILED"
    STALE = "STALE"


@dataclass
class McpCapability:
    """Discovered MCP tool, resource, or prompt capability."""

    capability_id: str
    server_id: str
    name: str
    description: str
    primitive: str = "tool"
    input_schema: dict[str, Any] = field(default_factory=dict)
    required_permission: PermissionLevel = PermissionLevel.READ_CONTENT
    data_classification: DataClassification = DataClassification.INTERNAL
    verification_state: CapabilityVerificationState = CapabilityVerificationState.DISCOVERED
    last_verified_at: str | None = None
    enabled: bool = False
    internal_capability: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "capability_id": self.capability_id,
            "server_id": self.server_id,
            "name": self.name,
            "description": self.description,
            "primitive": self.primitive,
            "input_schema": dict(self.input_schema),
            "required_permission": self.required_permission.name,
            "data_classification": self.data_classification.value,
            "verification_state": self.verification_state.value,
            "last_verified_at": self.last_verified_at,
            "enabled": self.enabled,
            "internal_capability": self.internal_capability,
        }


@dataclass
class McpServerConfig:
    """Registered external MCP server configuration and truthful status."""

    server_id: str
    display_name: str
    provider_id: str
    transport: McpTransport = McpTransport.STREAMABLE_HTTP
    endpoint: str = ""
    auth_env_var: str | None = None
    default_access: str = "read_only"
    enabled: bool = True
    status: McpConnectionStatus = McpConnectionStatus.NOT_CONFIGURED
    protocol_version: str = "2025-03-26"
    capabilities: dict[str, McpCapability] = field(default_factory=dict)
    last_checked_at: str | None = None
    last_error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "server_id": self.server_id,
            "display_name": self.display_name,
            "provider_id": self.provider_id,
            "transport": self.transport.value,
            "endpoint": self.endpoint,
            "auth_env_var": self.auth_env_var,
            "default_access": self.default_access,
            "enabled": self.enabled,
            "status": self.status.value,
            "protocol_version": self.protocol_version,
            "capabilities": [cap.to_dict() for cap in self.capabilities.values()],
            "last_checked_at": self.last_checked_at,
            "last_error": self.last_error,
        }


class McpServerRegistry:
    """Registry of external MCP servers and their discovered capabilities."""

    def __init__(
        self,
        *,
        url_config: UrlConfig | None = None,
        credential_manager: CredentialManager | None = None,
    ) -> None:
        self._url_config = url_config or UrlConfig()
        self._credentials = credential_manager or CredentialManager()
        self._servers: dict[str, McpServerConfig] = {}

    def evaluate_initial_status(self, server: McpServerConfig) -> McpConnectionStatus:
        """Compute truthful pre-connection status without fabricating Connected."""
        if server.transport != McpTransport.IN_MEMORY and not server.endpoint.strip():
            return McpConnectionStatus.NOT_CONFIGURED
        if server.auth_env_var:
            if not self._credentials.has_credential(server.provider_id) and not self._credentials.has_credential(
                server.auth_env_var
            ):
                return McpConnectionStatus.AUTHENTICATION_REQUIRED
        return McpConnectionStatus.CONFIGURED

    def register_server(
        self,
        *,
        server_id: str,
        display_name: str,
        provider_id: str,
        transport: McpTransport | str = McpTransport.STREAMABLE_HTTP,
        endpoint: str = "",
        auth_env_var: str | None = None,
        default_access: str = "read_only",
        enabled: bool = True,
        allow_local: bool = True,
    ) -> McpServerConfig:
        """Validate and register an MCP server with truthful initial status."""
        if not server_id or not server_id.strip():
            raise ValueError("server_id must be non-empty")

        resolved_transport = (
            transport if isinstance(transport, McpTransport) else McpTransport(transport)
        )
        cleaned_endpoint = endpoint.strip()
        if cleaned_endpoint and resolved_transport in {McpTransport.STREAMABLE_HTTP, McpTransport.SSE}:
            self._url_config.validate_endpoint(cleaned_endpoint, allow_local=allow_local)

        if auth_env_var:
            existing = self._credentials.get_record(provider_id)
            if existing is None:
                self._credentials.register_credential(
                    provider_id=provider_id,
                    env_var=auth_env_var,
                )

        config = McpServerConfig(
            server_id=server_id.strip(),
            display_name=display_name.strip(),
            provider_id=provider_id.strip(),
            transport=resolved_transport,
            endpoint=cleaned_endpoint,
            auth_env_var=auth_env_var,
            default_access=default_access,
            enabled=enabled,
            last_checked_at=_utc_now_iso(),
        )
        config.status = self.evaluate_initial_status(config)
        self._servers[config.server_id] = config
        return config

    def get_server(self, server_id: str) -> McpServerConfig | None:
        """Return registered server config or None."""
        return self._servers.get(server_id)

    def list_servers(self) -> list[dict[str, Any]]:
        """Return serialized server configurations with truthful statuses."""
        return [srv.to_dict() for srv in self._servers.values()]

    def set_status(
        self,
        server_id: str,
        status: McpConnectionStatus,
        *,
        error: str | None = None,
    ) -> McpServerConfig:
        """Update a server's connection status truthfully."""
        srv = self._servers.get(server_id)
        if srv is None:
            raise KeyError(f"Unknown MCP server: {server_id!r}")
        srv.status = status
        srv.last_checked_at = _utc_now_iso()
        srv.last_error = self._credentials.redact_text(error) if error else None
        return srv

    def store_capabilities(
        self,
        server_id: str,
        capabilities: Sequence[Mapping[str, Any]],
    ) -> list[McpCapability]:
        """Store discovered capabilities as unverified until schema/safety checks pass."""
        srv = self._servers.get(server_id)
        if srv is None:
            raise KeyError(f"Unknown MCP server: {server_id!r}")

        stored: list[McpCapability] = []
        seen_names: set[str] = set()
        for raw in capabilities:
            name = str(raw.get("name", "")).strip()
            if not name:
                continue
            seen_names.add(name)
            cap_id = str(raw.get("capability_id") or f"cap_{server_id}_{name}")
            schema = raw.get("input_schema") or raw.get("inputSchema") or {}
            if not isinstance(schema, Mapping):
                schema = {}
            existing = srv.capabilities.get(name)
            schema_dict = dict(schema)
            # Invalidate verification if schema changed.
            if existing and existing.input_schema != schema_dict:
                state = CapabilityVerificationState.STALE
                enabled = False
            elif existing:
                state = existing.verification_state
                enabled = existing.enabled
            else:
                state = CapabilityVerificationState.SCHEMA_VALID if isinstance(schema, Mapping) else CapabilityVerificationState.DISCOVERED
                enabled = False

            cap = McpCapability(
                capability_id=cap_id,
                server_id=server_id,
                name=name,
                description=str(raw.get("description", "")),
                primitive=str(raw.get("primitive", "tool")),
                input_schema=schema_dict,
                required_permission=raw.get("required_permission", PermissionLevel.READ_CONTENT),
                data_classification=raw.get("data_classification", DataClassification.INTERNAL),
                verification_state=state,
                last_verified_at=existing.last_verified_at if existing and state != CapabilityVerificationState.STALE else None,
                enabled=enabled,
                internal_capability=raw.get("internal_capability"),
            )
            srv.capabilities[name] = cap
            stored.append(cap)

        # Mark removed capabilities as STALE and disable them.
        for old_name, old_cap in srv.capabilities.items():
            if old_name not in seen_names:
                old_cap.verification_state = CapabilityVerificationState.STALE
                old_cap.enabled = False

        return stored

    def mark_capability_verified(
        self,
        server_id: str,
        capability_name: str,
        *,
        verified: bool = True,
    ) -> McpCapability:
        """Transition a capability to VERIFIED (enabled) or FAILED (disabled)."""
        srv = self._servers.get(server_id)
        if srv is None:
            raise KeyError(f"Unknown MCP server: {server_id!r}")
        cap = srv.capabilities.get(capability_name)
        if cap is None:
            raise KeyError(f"Unknown capability {capability_name!r} on server {server_id!r}")
        cap.verification_state = (
            CapabilityVerificationState.VERIFIED if verified else CapabilityVerificationState.FAILED
        )
        cap.enabled = verified
        cap.last_verified_at = _utc_now_iso()
        return cap
