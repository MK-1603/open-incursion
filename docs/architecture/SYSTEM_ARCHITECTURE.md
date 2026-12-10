# System Architecture — OpenClone 1.0.0

OpenClone is organized around a single Python core engine serving both CLI and Desktop interfaces:

- **Interface Layer:**
  - Mode A: System terminal CLI & shell (`src/openclone/cli.py`, `src/openclone/terminal/`)
  - Mode B: Dedicated Desktop Terminal (`src/openclone/desktop/`)
  - Headless MCP Server (`src/openclone/mcp/server.py`, `mcp/server.py`)
- **Governance & Security Layer:**
  - `src/openclone/security/` (RBAC, prompt-injection firewall, secret redaction)
  - `src/openclone/core/runtime_paths.py` (frozen-aware read-only bundle vs mutable user config/data)
- **Intelligence & Engineering Layer:**
  - `src/openclone/intelligence/` (`IntelligenceHub`, `AgentRegistry`, `PromptEngine`)
  - `src/openclone/engineering/` (`EngineeringIntelligenceService`, `MKFrameworkBridge`)
  - `src/openclone/uiux/` (UI/UX auditors and tokens)
- **Integrations & Deployment Layer:**
  - `src/openclone/accounts/` (`UnifiedProviderRegistry`, `UnifiedProviderRouter`, `GitHub`, `OpenAI`, `ChatGPT`, `Claude`, `Vercel`)
  - `src/openclone/git_agent/`, `src/openclone/deploy/`
