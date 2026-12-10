# Tool, Plugin & MCP Integration (`src/openclone/mcp/`, `integrations/`, `connectors/`)

- **MCP Server (`src/openclone/mcp/server.py`, `.mcp.json`):** `OpenCloneMCPServer` implements JSON-RPC 2.0 over stdio.
- **Tool Registry (`src/openclone/intelligence/tool_registry.py`):** Registers external/internal tools (`tool-context7`, `tool-coderabbit`, `tool-playwright-cli`, `tool-ralph-loop`, `tool-antigravity`, etc.).
- **IDE & Host Adapters (`integrations/adapters/`, `connectors/adapters/`):** Modular adapters for Antigravity, VS Code, Cursor, JetBrains, Windsurf, Zed, ChatGPT, Claude, Gemini, and Generic MCP.
- **MIE Providers (`src/openclone/mie/providers/`):** Zero-dependency HTTP clients for OpenAI, Anthropic, Gemini, Ollama, and xAI.
