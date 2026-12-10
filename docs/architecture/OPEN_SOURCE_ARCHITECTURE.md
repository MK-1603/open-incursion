# OpenClone 1.0.0 — Full Open-Source Architecture

OpenClone is a **100% open-source** AI Software Engineering Platform licensed under the [MIT License](../../LICENSE). There is no hybrid open-core split, no proprietary private execution engine, and no hidden paid backend service.

## 1. Open-Source Modules (All Included in Public Repository)
- **CLI & Interactive Shell:** `src/openclone/cli.py`, `src/openclone/terminal/` (`CommandRegistry`, `OpenCloneShell`, `TerminalManager`)
- **Dedicated Desktop Terminal:** `src/openclone/desktop/` (`DesktopCoreBridge`, `OpenCloneDesktopApp`) sharing the exact same Python core
- **Intelligence & Engineering:** `src/openclone/intelligence/`, `src/openclone/engineering/`, `agents/`, `skills/`, `framework/`
- **Provider & Account Adapters:** `src/openclone/accounts/`, `src/openclone/ai/` (`OpenAI API`, `ChatGPT`, `Claude`, `GitHub`, `Vercel`, plus extensible provider registry)
- **Security & Governance:** `src/openclone/security/` (RBAC, firewall, secret redaction, input/path validation)
- **MCP & Workflows:** `src/openclone/mcp/server.py`, `mcp/server.py`, `src/openclone/orchestration/`

## 2. Runtime Data Protection Boundary
While all application source code is open source, **runtime user data stays strictly private and external to the repository/install directory**:
- **Windows Config:** `%APPDATA%\OpenClone` (`OPENCLONE_CONFIG_DIR`)
- **Windows Data/Logs:** `%LOCALAPPDATA%\OpenClone` (`OPENCLONE_DATA_DIR`)
- **Credentials:** Encrypted via Windows DPAPI (`windows-dpapi`) or read from local environment variables (`.env` is gitignored; `.env.example` contains placeholders only).
