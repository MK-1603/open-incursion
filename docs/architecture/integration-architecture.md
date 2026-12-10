# Integration Architecture

Open Incursion separates **direct AI model inference**, **external MCP tool execution**, and **read-only Core MCP exposure** behind explicit policy and validation boundaries.

## 1. AI Provider Routing (`src/open_incursion/providers/router.py`)

- `AiProviderRegistry` tracks model-inference providers (`ProviderRecord`) and model metadata (`ModelRecord`).
- Configuration is determined strictly from environment variables (`os.environ.get(env_var_name)`): a provider reports `"configured"` only when its key is non-empty, and `"not_configured"` otherwise.
- `AiTaskRouter.route(RoutingRequest)` selects eligible models based on task category, required capabilities, modalities, context window, structured output/tool-calling/streaming requirements, privacy classification, and cost constraints, returning a `RoutingDecision` with a fallback chain.

## 2. External MCP Tool Gateway (`src/open_incursion/mcp/`)

External MCP servers are managed through four cooperating components:

- `McpServerRegistry` (`server_registry.py`): Registers servers with transport (`streamable_http`, `sse`, `stdio`, `in_memory`), endpoint, auth env var, and capability verification state (`DISCOVERED` -> `SCHEMA_VALID` -> `TESTED` -> `VERIFIED`).
- `McpClientManager` (`client_manager.py`): Manages client connections and capability invocation.
- `McpHealthMonitor` (`health_monitor.py`): Tracks server connection health.
- `ToolExecutionGateway` (`gateway.py`): Single enforcement point (`invoke_external_capability`) that validates:
  1. Server and capability existence and `VERIFIED` state.
  2. `PolicyEngine` authorization (`PermissionLevel`, `DataClassification`, project scope).
  3. JSON-schema argument types (`_validate_arguments`).
  4. Prompt-injection screening on untrusted responses (`_screen_untrusted_content`), tagging outputs with `trust_level = "UNTRUSTED_EXTERNAL_DATA"`.

## 3. Read-Only Core MCP Server (`src/open_incursion/mcp/core_server.py`)

`OpenIncursionCoreMcpServer` (`SERVER_INFO = {"name": "open-incursion-core", "version": "0.1.0"}`, `PROTOCOL_VERSION = "2025-03-26"`) exposes approved/active project planning state to external hosts strictly read-only. See [MCP Integration](../integrations/mcp.md) for its tools, resources, and prompts.

## 4. URL & Redirect Security (`src/open_incursion/config/urls.py`)

`UrlConfig` centralizes `dev` (`http://127.0.0.1:8787`) and `prod` (`https://platform.open-incursion.local`) base URLs, the 14 `NAMED_UI_ROUTES`, open-redirect protection (`validate_redirect`), and query-string credential rejection (`reject_credentials_in_query` blocks keys like `token`, `api_key`, `secret`, `password`, `authorization`).
