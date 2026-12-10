# Repository Structure

This document defines the canonical top-level layout and governance boundaries for `open-incursion-private`.

## Root Files

### Essential Project & Governance Files
- `README.md` — Primary project overview and quickstart.
- `LICENSE` / `NOTICE` — Licensing and legal notices.
- `SECURITY.md` — Vulnerability disclosure and security policy.
- `CHANGELOG.md` — Release history.
- `CONTRIBUTING.md` / `CODE_OF_CONDUCT.md` / `GOVERNANCE.md` / `SUPPORT.md` — Community and maintainer governance.
- `DOCUMENTATION_GOVERNANCE.md` — Document lifecycle (`ACTIVE -> REVIEWED -> SUPERSEDED -> ARCHIVED -> REMOVED`), categories, and ownership.
- `REPOSITORY_STRUCTURE.md` — This structural reference.
- `CLEANUP_CHANGELOG.md` — Record of repository governance and cleanup actions.
- `PROJECT.md` / `USER_GUIDE.md` — Project specification and user guide.

### Authoritative Agent & Adapter Instructions
- `AGENTS.md` (paired with `AGENT.md`) — Authoritative instruction source for all AI coding agents. See [docs/architecture/instruction-governance.md](docs/architecture/instruction-governance.md).
- `CLAUDE.md`, `GEMINI.md`, `CONVENTIONS.md`, `.rules` — Generated/synced adapter targets managed by `tools/build_adapters.py` and preserved for runtime/test compatibility.

### Packaging, Manifests & Tooling
- `pyproject.toml`, `requirements-dev.txt`, `package.json`, `VERSION` — Python and Node package metadata and version pinning.
- `.mcp.json`, `openclone.manifest.json`, `plugin.json`, `skills-lock.json` — MCP server, OpenClone manifest, plugin, and skill lock configurations.
- `.gitignore`, `.gitattributes`, `.editorconfig`, `.env.example`, `cliff.toml` — Git, editor, environment template, and changelog configs.
- `aisdf.py`, `build-windows.ps1`, `setup.ps1` — CLI entrypoint and Windows build/setup scripts.

## Top-Level Directories

### Core Application, Runtime & Tests
- `src/` — Primary Python source packages (`src/openclone/`, `src/security/`, `src/security/rbac_debugger/`, etc.).
- `tests/` — Automated test suites (`tests/test_open_incursion_platform.py`, `tests/test_security_and_debugger.py`, `tests/test_non_destructive_modernization.py`, `tests/test_adapters_and_mcp.py`, etc.).
- `openclone/`, `core/`, `runtime/`, `modules/`, `framework/`, `apps/`, `extensions/` — Platform runtime, core modules, and extension surfaces.
- `tools/`, `scripts/`, `packaging/`, `release/`, `distributions/` — Build, adapter generation (`tools/build_adapters.py`), packaging, and release automation.

### Agent Capabilities, Skills, Workflows & Integrations
- `agents/`, `skills/`, `rules/`, `workforce/`, `mcp/`, `integrations/`, `plugins/`, `adapters/`, `catalog/`, `registry/` — Agent definitions, skills, rules, MCP integrations, and plugin/catalog registries.
- `.github/`, `.vscode/`, `.devcontainer/`, `.cursor/`, `.claude/`, `.claude-plugin/`, `.codex-plugin/`, `.agent-plugin/`, `.agents/`, `.aiassistant/`, `.clinerules/`, `.continue/`, `.kiro/`, `.roo/`, `.trae/`, `.windsurf/` — IDE, CI/CD, and multi-agent provider configurations.

### Documentation, Audits, Reports & Archives
- `docs/` — Structured documentation:
  - `docs/architecture/` — System architecture and [instruction-governance.md](docs/architecture/instruction-governance.md).
  - `docs/reports/` — Consolidated [engineering-baseline.md](docs/reports/engineering-baseline.md) and active technical reports.
  - `docs/archive/openclone/` — Archived historical root reports (`HANDOFF.md`, `PROGRESS.md`, `RELEASE-NOTES.md`, `MIGRATION_GUIDE.md`).
- `documentation/` — Categorized reference documentation (`security/`, `debugging/`, `engineering-references/`).
- `reports/` — Active security, RBAC, and debugger audit reports.
- `AUDIT/` — Non-destructive modernization inventory (`PRESERVATION_INVENTORY.json`) and audit deliverables (preserved for test compatibility).
- `archive/` — Legacy blueprints, prompts, and historical reports.

### Gitignored Local State & Caches
- `.pytest_cache/`, `__pycache__/`, `.installer-tests/`, `dist/`, `.openclone/`, `.aisdf/`, `.taste-skill/` — Local runtime state and build/test caches (excluded by `.gitignore`).
