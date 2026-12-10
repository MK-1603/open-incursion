"""Outbound MCP client connection, capability discovery, and invocation manager."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Callable, Mapping

from src.open_incursion.mcp.health_monitor import ConnectionHealthMonitor
from src.open_incursion.mcp.server_registry import (
    McpCapability,
    McpConnectionStatus,
    McpServerConfig,
    McpServerRegistry,
    McpTransport,
)
from src.open_incursion.security.policy import AuditLogger, CredentialManager

TransportHandler = Callable[[str, dict[str, Any]], dict[str, Any]]


class McpClientError(RuntimeError):
    """Normalized MCP client error."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class McpClientManager:
    """Manages outbound MCP protocol connections, discovery, and tool calls."""

    def __init__(
        self,
        *,
        registry: McpServerRegistry | None = None,
        credential_manager: CredentialManager | None = None,
        health_monitor: ConnectionHealthMonitor | None = None,
        audit_logger: AuditLogger | None = None,
    ) -> None:
        self.credentials = credential_manager or CredentialManager()
        self.registry = registry or McpServerRegistry(credential_manager=self.credentials)
        self.health = health_monitor or ConnectionHealthMonitor(
            self.registry, credential_manager=self.credentials
        )
        self.audit = audit_logger or AuditLogger(credential_manager=self.credentials)
        self._transports: dict[str, TransportHandler] = {}
        self._sessions: dict[str, dict[str, Any]] = {}

    def register_transport(self, server_id: str, handler: TransportHandler) -> None:
        """Attach an in-process or mock JSON-RPC transport handler for a server."""
        if self.registry.get_server(server_id) is None:
            raise KeyError(f"Unknown MCP server: {server_id!r}")
        self._transports[server_id] = handler

    def _require_ready_server(self, server_id: str) -> McpServerConfig:
        srv = self.registry.get_server(server_id)
        if srv is None:
            raise McpClientError("SERVER_NOT_FOUND", f"Unknown MCP server: {server_id!r}")
        if not srv.enabled:
            raise McpClientError("SERVER_DISABLED", f"MCP server {server_id!r} is disabled")
        if srv.transport != McpTransport.IN_MEMORY and not srv.endpoint.strip():
            self.registry.set_status(server_id, McpConnectionStatus.NOT_CONFIGURED)
            raise McpClientError("NOT_CONFIGURED", f"MCP server {server_id!r} has no endpoint configured")
        if srv.auth_env_var and not (
            self.credentials.has_credential(srv.provider_id)
            or self.credentials.has_credential(srv.auth_env_var)
        ):
            self.registry.set_status(server_id, McpConnectionStatus.AUTHENTICATION_REQUIRED)
            raise McpClientError(
                "AUTHENTICATION_REQUIRED",
                f"Credential {srv.auth_env_var!r} is required for {server_id!r}",
            )
        return srv

    def _send_rpc(
        self,
        server_id: str,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        timeout_seconds: float = 15.0,
    ) -> dict[str, Any]:
        srv = self._require_ready_server(server_id)
        payload = {
            "jsonrpc": "2.0",
            "id": f"rpc_{server_id}_{method}",
            "method": method,
            "params": params or {},
        }

        if server_id in self._transports:
            try:
                response = self._transports[server_id](method, params or {})
                return response if isinstance(response, dict) else {"result": response}
            except McpClientError:
                raise
            except Exception as exc:
                safe = self.credentials.redact_text(str(exc))
                self.registry.set_status(server_id, McpConnectionStatus.FAILED, error=safe)
                raise McpClientError("PROVIDER_ERROR", safe) from exc

        if srv.transport != McpTransport.STREAMABLE_HTTP:
            self.registry.set_status(
                server_id,
                McpConnectionStatus.FAILED,
                error=f"No transport handler available for {srv.transport.value}",
            )
            raise McpClientError(
                "SERVER_UNREACHABLE",
                f"No transport handler registered for {srv.transport.value} server {server_id!r}",
            )

        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        secret = self.credentials.resolve_secret(srv.provider_id)
        if secret:
            headers["Authorization"] = f"Bearer {secret}"

        req = urllib.request.Request(
            srv.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                parsed = json.loads(raw) if raw else {}
                if isinstance(parsed, dict) and "error" in parsed:
                    err_msg = self.credentials.redact_text(str(parsed["error"]))
                    raise McpClientError("PROTOCOL_ERROR", err_msg)
                if isinstance(parsed, dict) and "result" in parsed:
                    result = parsed["result"]
                    return result if isinstance(result, dict) else {"value": result}
                return parsed if isinstance(parsed, dict) else {"value": parsed}
        except urllib.error.HTTPError as exc:
            if exc.code in {401, 403}:
                self.registry.set_status(
                    server_id,
                    McpConnectionStatus.AUTHENTICATION_REQUIRED,
                    error=f"HTTP {exc.code} authentication/authorization failure",
                )
                raise McpClientError("AUTHENTICATION_FAILED", f"HTTP {exc.code}") from exc
            safe = self.credentials.redact_text(f"HTTP {exc.code}: {exc.reason}")
            self.registry.set_status(server_id, McpConnectionStatus.FAILED, error=safe)
            raise McpClientError("PROVIDER_ERROR", safe) from exc
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            safe = self.credentials.redact_text(str(exc))
            self.registry.set_status(server_id, McpConnectionStatus.FAILED, error=safe)
            raise McpClientError("SERVER_UNREACHABLE", safe) from exc

    def connect(self, server_id: str, *, timeout_seconds: float = 15.0) -> dict[str, Any]:
        """Perform real MCP initialize handshake; never fabricates Connected."""
        snap = self.health.probe(
            server_id,
            probe_fn=lambda: self._send_rpc(
                server_id,
                "initialize",
                {
                    "protocolVersion": "2025-03-26",
                    "clientInfo": {"name": "open-incursion", "version": "0.1.0"},
                    "capabilities": {},
                },
                timeout_seconds=timeout_seconds,
            ),
        )
        if snap.status in {McpConnectionStatus.CONNECTED, McpConnectionStatus.OPERATIONAL}:
            self._sessions[server_id] = {"initialized": True, "checked_at": snap.last_checked_at}
        return snap.to_dict()

    def disconnect(self, server_id: str) -> None:
        """Close local session state and revert status truthfully to Configured."""
        self._sessions.pop(server_id, None)
        srv = self.registry.get_server(server_id)
        if srv is not None:
            self.registry.set_status(server_id, self.registry.evaluate_initial_status(srv))

    def discover_capabilities(self, server_id: str, *, timeout_seconds: float = 15.0) -> list[McpCapability]:
        """Discover tools, resources, and prompts from a connected server."""
        if server_id not in self._sessions:
            self.connect(server_id, timeout_seconds=timeout_seconds)

        discovered: list[dict[str, Any]] = []
        for method, primitive, key in (
            ("tools/list", "tool", "tools"),
            ("resources/list", "resource", "resources"),
            ("prompts/list", "prompt", "prompts"),
        ):
            try:
                res = self._send_rpc(server_id, method, {}, timeout_seconds=timeout_seconds)
            except McpClientError:
                continue
            items = res.get(key, [])
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, Mapping):
                        entry = dict(item)
                        entry.setdefault("primitive", primitive)
                        if primitive == "resource" and "name" not in entry and "uri" in entry:
                            entry["name"] = str(entry["uri"])
                        discovered.append(entry)

        return self.registry.store_capabilities(server_id, discovered)

    def verify_capability(self, server_id: str, capability_name: str) -> McpCapability:
        """Verify a discovered capability so it can be used by the gateway."""
        cap = self.registry.mark_capability_verified(server_id, capability_name, verified=True)
        srv = self.registry.get_server(server_id)
        if srv and srv.status == McpConnectionStatus.CONNECTED:
            self.registry.set_status(server_id, McpConnectionStatus.OPERATIONAL)
        return cap

    def invoke_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        timeout_seconds: float = 15.0,
    ) -> dict[str, Any]:
        """Invoke a tool on an external MCP server and record execution health."""
        if server_id not in self._sessions:
            self.connect(server_id, timeout_seconds=timeout_seconds)
        try:
            result = self._send_rpc(
                server_id,
                "tools/call",
                {"name": tool_name, "arguments": arguments or {}},
                timeout_seconds=timeout_seconds,
            )
            self.health.record_execution_outcome(server_id, success=True)
            return result
        except McpClientError as exc:
            self.health.record_execution_outcome(server_id, success=False, error=exc.message)
            raise
