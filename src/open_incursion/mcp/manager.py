"""MCP and Integration Management Layer.

Implements truthful connection status reporting, capability discovery,
and read-only Open Incursion Core MCP resource exposure.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class ConnectionStatus(str, Enum):
    NOT_CONFIGURED = "Not configured"
    CONFIGURED = "Configured"
    AUTH_REQUIRED = "Authentication required"
    CONNECTED = "Connected"
    OPERATIONAL = "Operational"
    DEGRADED = "Degraded"
    FAILED = "Failed"


@dataclass
class McpServerEntry:
    id: str
    command: str
    args: List[str]
    status: str
    env_keys: List[str]
    last_checked: str
    notes: str = ""


class McpIntegrationManager:
    """Centralized MCP & external integration manager with truthful status."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root.resolve()

    def list_servers(self) -> List[Dict[str, Any]]:
        """Read .mcp.json and report truthful configuration/auth status without exposing secrets."""
        mcp_file = self.workspace_root / ".mcp.json"
        now = datetime.now(timezone.utc).isoformat()
        if not mcp_file.is_file():
            return []
        try:
            data = json.loads(mcp_file.read_text(encoding="utf-8"))
        except Exception as exc:
            return [asdict(McpServerEntry(
                id="mcp-config-error",
                command="",
                args=[],
                status=ConnectionStatus.FAILED.value,
                env_keys=[],
                last_checked=now,
                notes=f"Invalid .mcp.json: {exc}",
            ))]

        servers = data.get("mcpServers", {})
        results: List[Dict[str, Any]] = []
        for name, cfg in servers.items():
            env_map = cfg.get("env", {}) if isinstance(cfg, dict) else {}
            env_keys = list(env_map.keys())
            missing_env = [k for k in env_keys if not os.environ.get(k)]
            if missing_env:
                status = ConnectionStatus.AUTH_REQUIRED.value
                notes = f"Missing environment credentials: {', '.join(missing_env)}"
            elif cfg.get("command") or cfg.get("url"):
                status = ConnectionStatus.CONFIGURED.value
                notes = "Configured locally; live handshake not yet executed."
            else:
                status = ConnectionStatus.NOT_CONFIGURED.value
                notes = "Incomplete server definition."
            results.append(asdict(McpServerEntry(
                id=name,
                command=str(cfg.get("command", cfg.get("url", ""))),
                args=list(cfg.get("args", [])),
                status=status,
                env_keys=env_keys,
                last_checked=now,
                notes=notes,
            )))
        return results

    def core_mcp_resources(self) -> Dict[str, Any]:
        """Expose read-only Open Incursion Core MCP planning resources."""
        return {
            "server": "open-incursion-core",
            "mode": "read_only_planning",
            "resources": [
                {"uri": "openincursion://project/summary", "description": "Project summary and scope"},
                {"uri": "openincursion://planning/stages", "description": "Planning stage status"},
                {"uri": "openincursion://planning/requirements", "description": "Approved requirements"},
                {"uri": "openincursion://planning/artifacts", "description": "Approved planning artifacts"},
            ],
        }
