"""Read-only Open Incursion Core MCP Server exposing planning knowledge to external hosts."""

from __future__ import annotations

import json
from typing import Any, Callable, Mapping, Sequence

from src.open_incursion.mcp.server_registry import McpServerRegistry
from src.open_incursion.security.policy import (
    AuditLogger,
    DataClassification,
    PermissionLevel,
    PolicyEngine,
)

ProjectProvider = Callable[[str], dict[str, Any] | None]


class OpenIncursionCoreMcpServer:
    """Read-only MCP server (MCP-001) exposing project summary, stages, requirements, and artifacts."""

    PROTOCOL_VERSION = "2025-03-26"
    SERVER_INFO = {"name": "open-incursion-core", "version": "0.1.0"}

    def __init__(
        self,
        *,
        policy_engine: PolicyEngine | None = None,
        audit_logger: AuditLogger | None = None,
        server_registry: McpServerRegistry | None = None,
        project_provider: ProjectProvider | None = None,
    ) -> None:
        self._audit = audit_logger or AuditLogger()
        self._policy = policy_engine or PolicyEngine(audit_logger=self._audit)
        self._registry = server_registry
        self._project_provider = project_provider
        self._projects: dict[str, dict[str, Any]] = {
            "default": {
                "project_id": "default",
                "name": "Open Incursion Platform",
                "mode": "new_project",
                "status": "PLANNING_ACTIVE",
                "summary": "Planning-first engineering intelligence platform with MCP boundary.",
                "stages": [
                    {"stage_id": "stage_1", "name": "Context & Discovery", "status": "COMPLETED"},
                    {"stage_id": "stage_2", "name": "Architecture & MCP Design", "status": "IN_PROGRESS"},
                    {"stage_id": "stage_3", "name": "Independent Review", "status": "PENDING"},
                ],
                "requirements": [
                    {
                        "id": "REQ-001",
                        "title": "Enforce planning-only boundary",
                        "status": "APPROVED",
                        "evidence": "directly_observed",
                    },
                    {
                        "id": "REQ-002",
                        "title": "Truthful MCP connection status reporting",
                        "status": "APPROVED",
                        "evidence": "documentation",
                    },
                ],
                "artifacts": [
                    {
                        "artifact_id": "art_blueprint_01",
                        "title": "End-to-End MCP Integration Blueprint",
                        "type": "architecture_spec",
                        "status": "APPROVED",
                    }
                ],
            }
        }

    def register_project(self, project_id: str, data: Mapping[str, Any]) -> dict[str, Any]:
        """Register or update read-only project planning data exposed by the server."""
        record = dict(data)
        record.setdefault("project_id", project_id)
        record.setdefault("stages", [])
        record.setdefault("requirements", [])
        record.setdefault("artifacts", [])
        self._projects[project_id] = record
        return record

    def _get_project(self, project_id: str) -> dict[str, Any] | None:
        if self._project_provider is not None:
            provided = self._project_provider(project_id)
            if provided is not None:
                return provided
        return self._projects.get(project_id)

    def _authorize(
        self,
        *,
        actor: str,
        project_id: str,
        operation: str,
        authorized_projects: Sequence[str] | None = None,
    ) -> None:
        decision = self._policy.evaluate(
            actor=actor,
            project_id=project_id,
            operation=operation,
            required_permission=PermissionLevel.READ_CONTENT,
            granted_permission=PermissionLevel.READ_CONTENT,
            data_classification=DataClassification.INTERNAL,
            authorized_projects=authorized_projects,
            connection_id="open_incursion_core",
        )
        if not decision.allowed:
            raise PermissionError(decision.reason)

    def list_tools(self) -> list[dict[str, Any]]:
        """Return read-only MCP tool definitions."""
        return [
            {
                "name": "project_get_summary",
                "description": "Read-only summary of an authorized Open Incursion project.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"project_id": {"type": "string"}},
                    "required": ["project_id"],
                },
            },
            {
                "name": "planning_list_stages",
                "description": "List planning stages and statuses for a project.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"project_id": {"type": "string"}},
                    "required": ["project_id"],
                },
            },
            {
                "name": "requirements_search",
                "description": "Search approved project requirements (read-only).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string"},
                        "query": {"type": "string"},
                        "limit": {"type": "integer"},
                    },
                    "required": ["project_id"],
                },
            },
            {
                "name": "artifacts_list",
                "description": "List approved planning artifacts for a project.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"project_id": {"type": "string"}},
                    "required": ["project_id"],
                },
            },
            {
                "name": "connection_get_status",
                "description": "Read truthful MCP server connection statuses.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"project_id": {"type": "string"}},
                },
            },
        ]

    def list_resources(self, project_id: str = "default") -> list[dict[str, Any]]:
        """Return read-only planning resources for a project."""
        return [
            {
                "uri": f"openincursion://projects/{project_id}/summary",
                "name": "Project Summary",
                "description": "Approved project overview and planning mode",
                "mimeType": "application/json",
            },
            {
                "uri": f"openincursion://projects/{project_id}/stages",
                "name": "Planning Stages",
                "description": "Current planning stage progression and statuses",
                "mimeType": "application/json",
            },
            {
                "uri": f"openincursion://projects/{project_id}/requirements",
                "name": "Approved Requirements",
                "description": "Approved project requirements with evidence tags",
                "mimeType": "application/json",
            },
            {
                "uri": f"openincursion://projects/{project_id}/artifacts",
                "name": "Approved Artifacts",
                "description": "Approved planning artifacts and baselines",
                "mimeType": "application/json",
            },
        ]

    def list_prompts(self) -> list[dict[str, Any]]:
        """Return read-only planning prompts."""
        return [
            {
                "name": "summarize_approved_plan",
                "description": "Summarize an approved project plan without modifying state.",
                "arguments": [{"name": "project_id", "required": True}],
            },
            {
                "name": "review_requirements_ambiguity",
                "description": "Identify ambiguities in approved requirements.",
                "arguments": [{"name": "project_id", "required": True}],
            },
            {
                "name": "prepare_project_risk_review",
                "description": "Prepare a read-only project risk review.",
                "arguments": [{"name": "project_id", "required": True}],
            },
        ]

    def read_resource(
        self,
        uri: str,
        *,
        actor: str = "external_host",
        authorized_projects: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        """Read one of the 4 read-only planning resources."""
        prefix = "openincursion://projects/"
        if not uri.startswith(prefix):
            raise ValueError(f"Unsupported resource URI: {uri!r}")
        remainder = uri[len(prefix) :]
        parts = remainder.split("/", 1)
        if len(parts) != 2:
            raise ValueError(f"Malformed resource URI: {uri!r}")
        project_id, resource_kind = parts[0], parts[1]

        self._authorize(
            actor=actor,
            project_id=project_id,
            operation=f"resources/read:{resource_kind}",
            authorized_projects=authorized_projects,
        )
        project = self._get_project(project_id)
        if project is None:
            raise KeyError(f"Project not found: {project_id!r}")

        if resource_kind == "summary":
            payload = {
                "project_id": project["project_id"],
                "name": project.get("name", project_id),
                "mode": project.get("mode", "unknown"),
                "status": project.get("status", "UNKNOWN"),
                "summary": project.get("summary", ""),
            }
        elif resource_kind in {"stages", "requirements", "artifacts"}:
            payload = {
                "project_id": project["project_id"],
                resource_kind: project.get(resource_kind, []),
            }
        else:
            raise KeyError(f"Unknown planning resource: {resource_kind!r}")

        return {
            "contents": [
                {
                    "uri": uri,
                    "mimeType": "application/json",
                    "text": json.dumps(payload, indent=2),
                }
            ]
        }

    def call_tool(
        self,
        name: str,
        arguments: Mapping[str, Any] | None = None,
        *,
        actor: str = "external_host",
        authorized_projects: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        """Execute a read-only MCP tool with policy enforcement."""
        args = dict(arguments or {})
        project_id = str(args.get("project_id", "default"))
        self._authorize(
            actor=actor,
            project_id=project_id,
            operation=f"tools/call:{name}",
            authorized_projects=authorized_projects,
        )

        if name == "connection_get_status":
            servers = self._registry.list_servers() if self._registry else []
            return {"content": [{"type": "text", "text": json.dumps({"servers": servers})}], "data": {"servers": servers}}

        project = self._get_project(project_id)
        if project is None:
            raise KeyError(f"Project not found: {project_id!r}")

        if name == "project_get_summary":
            data = {
                "project_id": project["project_id"],
                "name": project.get("name", project_id),
                "mode": project.get("mode", "unknown"),
                "status": project.get("status", "UNKNOWN"),
                "summary": project.get("summary", ""),
            }
        elif name == "planning_list_stages":
            data = {"project_id": project_id, "stages": project.get("stages", [])}
        elif name == "requirements_search":
            query = str(args.get("query", "")).lower().strip()
            limit = int(args.get("limit", 20))
            reqs = project.get("requirements", [])
            if query:
                reqs = [r for r in reqs if query in json.dumps(r).lower()]
            data = {"project_id": project_id, "requirements": reqs[:limit]}
        elif name == "artifacts_list":
            data = {"project_id": project_id, "artifacts": project.get("artifacts", [])}
        else:
            raise KeyError(f"Unsupported or disallowed tool: {name!r}")

        return {
            "content": [{"type": "text", "text": json.dumps(data)}],
            "data": data,
            "readOnly": True,
        }

    def handle_request(
        self,
        request: Mapping[str, Any],
        *,
        actor: str = "external_host",
        authorized_projects: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        """Handle a JSON-RPC 2.0 MCP request."""
        req_id = request.get("id")
        method = str(request.get("method", ""))
        params = request.get("params") or {}
        if not isinstance(params, Mapping):
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": "params must be an object"},
            }

        try:
            if method == "initialize":
                result: dict[str, Any] = {
                    "protocolVersion": self.PROTOCOL_VERSION,
                    "serverInfo": self.SERVER_INFO,
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False},
                        "prompts": {"listChanged": False},
                    },
                }
            elif method == "ping":
                result = {"ok": True}
            elif method == "tools/list":
                result = {"tools": self.list_tools()}
            elif method == "tools/call":
                result = self.call_tool(
                    str(params.get("name", "")),
                    params.get("arguments") or {},
                    actor=actor,
                    authorized_projects=authorized_projects,
                )
            elif method == "resources/list":
                project_id = str(params.get("project_id", "default"))
                result = {"resources": self.list_resources(project_id)}
            elif method == "resources/read":
                result = self.read_resource(
                    str(params.get("uri", "")),
                    actor=actor,
                    authorized_projects=authorized_projects,
                )
            elif method == "prompts/list":
                result = {"prompts": self.list_prompts()}
            elif method == "prompts/get":
                prompt_name = str(params.get("name", ""))
                matches = [p for p in self.list_prompts() if p["name"] == prompt_name]
                if not matches:
                    raise KeyError(f"Unknown prompt: {prompt_name!r}")
                result = {
                    "description": matches[0]["description"],
                    "messages": [
                        {
                            "role": "user",
                            "content": {
                                "type": "text",
                                "text": f"Execute read-only planning prompt '{prompt_name}' for {params.get('arguments', {})}",
                            },
                        }
                    ],
                }
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except PermissionError as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32001, "message": str(exc)},
            }
        except (KeyError, ValueError) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": str(exc)},
            }
