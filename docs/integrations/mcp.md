# MCP Integration

Open Incursion implements both an **outbound MCP client/gateway** (`McpServerRegistry`, `McpClientManager`, `ToolExecutionGateway`) and an **in-process read-only Core MCP server** (`OpenIncursionCoreMcpServer`).

## Open Incursion Core MCP Server (`src/open_incursion/mcp/core_server.py`)

- **Server Info**: `name = "open-incursion-core"`, `version = "0.1.0"`
- **Protocol Version**: `2025-03-26`
- **Permission Posture**: Strictly read-only (`PermissionLevel.READ_CONTENT`, `DataClassification.INTERNAL`). All resource/tool calls pass through `PolicyEngine`.

### Exposed Tools (`list_tools`)

| Tool | Description | Required Arguments |
| :--- | :--- | :--- |
| `project_get_summary` | Read-only summary of an authorized project. | `project_id` |
| `planning_list_stages` | List planning stages and statuses for a project. | `project_id` |
| `requirements_search` | Search approved project requirements (optional `query`, `limit`). | `project_id` |
| `artifacts_list` | List approved planning artifacts for a project. | `project_id` |
| `connection_get_status` | Read truthful MCP server connection statuses. | *(none; optional `project_id`)* |

### Exposed Resources (`list_resources`)

All resources return `application/json` under the `openincursion://projects/<project_id>/` URI scheme:
- `openincursion://projects/<project_id>/summary` — Project overview and planning mode
- `openincursion://projects/<project_id>/stages` — Planning stage progression and statuses
- `openincursion://projects/<project_id>/requirements` — Approved requirements with evidence tags
- `openincursion://projects/<project_id>/artifacts` — Approved planning artifacts and baselines

### Exposed Prompts (`list_prompts`)

- `summarize_approved_plan` (`project_id`)
- `review_requirements_ambiguity` (`project_id`)
- `prepare_project_risk_review` (`project_id`)

## External MCP Server Registry & Statuses

`McpServerRegistry` (`src/open_incursion/mcp/server_registry.py`) supports `streamable_http`, `sse`, `stdio`, and `in_memory` transports, and reports truthful connection states via `McpConnectionStatus`:
- `Not configured`
- `Configured`
- `Authentication required`
- `Connected`
- `Operational`
- `Degraded`
- `Failed`

## REST API Inspection

When `PlatformServer` is running:
- `GET /api/v1/mcp/core` — Returns the Core MCP server's `tools`, `resources`, and `prompts`.
- `GET /api/v1/mcp/servers` — Returns registered external MCP servers and their current statuses.
