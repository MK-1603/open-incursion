"""Connection health monitoring across transport, auth, protocol, and capability dimensions."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

from src.open_incursion.mcp.server_registry import (
    CapabilityVerificationState,
    McpConnectionStatus,
    McpServerRegistry,
    McpTransport,
)
from src.open_incursion.security.policy import CredentialManager


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class ConnectionHealthSnapshot:
    """Separate health dimensions per Doc 11."""

    server_id: str
    status: McpConnectionStatus
    transport_status: str
    authentication_status: str
    protocol_status: str
    verified_capabilities: list[str] = field(default_factory=list)
    last_checked_at: str = field(default_factory=lambda: _utc_now().isoformat())
    last_success_at: str | None = None
    latency_ms: int | None = None
    status_source: str = "INITIAL"
    diagnostic_message: str = ""
    stale: bool = False

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data


class ConnectionHealthMonitor:
    """Tracks truthful, multi-dimensional health for registered MCP servers."""

    def __init__(
        self,
        registry: McpServerRegistry,
        credential_manager: CredentialManager | None = None,
    ) -> None:
        self._registry = registry
        self._credentials = credential_manager or CredentialManager()
        self._snapshots: dict[str, ConnectionHealthSnapshot] = {}

    def get_snapshot(self, server_id: str) -> ConnectionHealthSnapshot:
        """Return the current health snapshot, initializing truthfully from registry if needed."""
        if server_id in self._snapshots:
            return self._snapshots[server_id]

        srv = self._registry.get_server(server_id)
        if srv is None:
            raise KeyError(f"Unknown MCP server: {server_id!r}")

        auth_status = "NOT_REQUIRED"
        if srv.auth_env_var:
            has_cred = self._credentials.has_credential(srv.provider_id) or self._credentials.has_credential(
                srv.auth_env_var
            )
            auth_status = "VALID" if has_cred else "MISSING"

        verified = [
            name
            for name, cap in srv.capabilities.items()
            if cap.verification_state == CapabilityVerificationState.VERIFIED and cap.enabled
        ]

        snap = ConnectionHealthSnapshot(
            server_id=server_id,
            status=srv.status,
            transport_status="UNCONFIGURED" if srv.status == McpConnectionStatus.NOT_CONFIGURED else "IDLE",
            authentication_status=auth_status,
            protocol_status="UNINITIALIZED",
            verified_capabilities=verified,
            status_source="INITIAL",
            diagnostic_message=srv.last_error or "",
        )
        self._snapshots[server_id] = snap
        return snap

    def list_snapshots(self) -> list[dict[str, Any]]:
        """Return health snapshots for all registered servers."""
        for srv_dict in self._registry.list_servers():
            self.get_snapshot(srv_dict["server_id"])
        return [snap.to_dict() for snap in self._snapshots.values()]

    def probe(
        self,
        server_id: str,
        *,
        probe_fn: Callable[[], dict[str, Any]] | None = None,
    ) -> ConnectionHealthSnapshot:
        """Run a truthful health probe against a server; never fabricates Connected."""
        srv = self._registry.get_server(server_id)
        if srv is None:
            raise KeyError(f"Unknown MCP server: {server_id!r}")

        now_iso = _utc_now().isoformat()
        if srv.transport != McpTransport.IN_MEMORY and not srv.endpoint.strip():
            self._registry.set_status(server_id, McpConnectionStatus.NOT_CONFIGURED)
            snap = ConnectionHealthSnapshot(
                server_id=server_id,
                status=McpConnectionStatus.NOT_CONFIGURED,
                transport_status="UNCONFIGURED",
                authentication_status="UNKNOWN",
                protocol_status="UNINITIALIZED",
                last_checked_at=now_iso,
                status_source="ACTIVE_PROBE",
                diagnostic_message="Endpoint is not configured",
            )
            self._snapshots[server_id] = snap
            return snap

        if srv.auth_env_var and not (
            self._credentials.has_credential(srv.provider_id)
            or self._credentials.has_credential(srv.auth_env_var)
        ):
            self._registry.set_status(server_id, McpConnectionStatus.AUTHENTICATION_REQUIRED)
            snap = ConnectionHealthSnapshot(
                server_id=server_id,
                status=McpConnectionStatus.AUTHENTICATION_REQUIRED,
                transport_status="READY",
                authentication_status="MISSING",
                protocol_status="UNINITIALIZED",
                last_checked_at=now_iso,
                status_source="ACTIVE_PROBE",
                diagnostic_message=f"Missing required credential in env var {srv.auth_env_var}",
            )
            self._snapshots[server_id] = snap
            return snap

        if probe_fn is None:
            # No active transport probe provided: truthfully remain Configured, never Connected.
            self._registry.set_status(server_id, McpConnectionStatus.CONFIGURED)
            snap = ConnectionHealthSnapshot(
                server_id=server_id,
                status=McpConnectionStatus.CONFIGURED,
                transport_status="CONFIGURED",
                authentication_status="VALID" if srv.auth_env_var else "NOT_REQUIRED",
                protocol_status="UNINITIALIZED",
                last_checked_at=now_iso,
                status_source="ACTIVE_PROBE",
                diagnostic_message="Server is configured; no active transport handshake executed",
            )
            self._snapshots[server_id] = snap
            return snap

        start = _utc_now()
        try:
            result = probe_fn()
            latency_ms = int((_utc_now() - start).total_seconds() * 1000)
            degraded = bool(result.get("degraded", False))
            verified = [
                name
                for name, cap in srv.capabilities.items()
                if cap.verification_state == CapabilityVerificationState.VERIFIED and cap.enabled
            ]
            if degraded:
                status = McpConnectionStatus.DEGRADED
            elif verified:
                status = McpConnectionStatus.OPERATIONAL
            else:
                status = McpConnectionStatus.CONNECTED

            self._registry.set_status(server_id, status)
            snap = ConnectionHealthSnapshot(
                server_id=server_id,
                status=status,
                transport_status="CONNECTED",
                authentication_status="VALID" if srv.auth_env_var else "NOT_REQUIRED",
                protocol_status="READY",
                verified_capabilities=verified,
                last_checked_at=now_iso,
                last_success_at=now_iso,
                latency_ms=latency_ms,
                status_source="ACTIVE_PROBE",
                diagnostic_message=str(result.get("message", "Probe succeeded")),
                stale=False,
            )
        except Exception as exc:
            safe_err = self._credentials.redact_text(str(exc))
            self._registry.set_status(server_id, McpConnectionStatus.FAILED, error=safe_err)
            snap = ConnectionHealthSnapshot(
                server_id=server_id,
                status=McpConnectionStatus.FAILED,
                transport_status="UNREACHABLE",
                authentication_status="VALID" if srv.auth_env_var else "NOT_REQUIRED",
                protocol_status="ERROR",
                last_checked_at=now_iso,
                status_source="ACTIVE_PROBE",
                diagnostic_message=safe_err,
                stale=False,
            )

        self._snapshots[server_id] = snap
        return snap

    def record_execution_outcome(
        self,
        server_id: str,
        *,
        success: bool,
        latency_ms: int | None = None,
        error: str | None = None,
        degraded: bool = False,
    ) -> ConnectionHealthSnapshot:
        """Update health snapshot from an actual tool invocation outcome."""
        snap = self.get_snapshot(server_id)
        now_iso = _utc_now().isoformat()
        snap.last_checked_at = now_iso
        snap.status_source = "EXECUTION"
        snap.stale = False
        if latency_ms is not None:
            snap.latency_ms = latency_ms

        if success:
            snap.last_success_at = now_iso
            snap.transport_status = "CONNECTED"
            snap.protocol_status = "READY"
            snap.status = McpConnectionStatus.DEGRADED if degraded else McpConnectionStatus.OPERATIONAL
            snap.diagnostic_message = "Execution succeeded"
            self._registry.set_status(server_id, snap.status)
        else:
            safe_err = self._credentials.redact_text(error or "Execution failed")
            snap.status = McpConnectionStatus.DEGRADED if degraded else McpConnectionStatus.FAILED
            snap.diagnostic_message = safe_err
            self._registry.set_status(server_id, snap.status, error=safe_err)
        return snap

    def mark_stale_if_expired(self, server_id: str, max_age_seconds: int = 300) -> ConnectionHealthSnapshot:
        """Mark snapshot stale if last_checked_at is older than max_age_seconds."""
        snap = self.get_snapshot(server_id)
        try:
            checked = datetime.fromisoformat(snap.last_checked_at)
            if (_utc_now() - checked).total_seconds() > max_age_seconds:
                snap.stale = True
        except ValueError:
            snap.stale = True
        return snap
