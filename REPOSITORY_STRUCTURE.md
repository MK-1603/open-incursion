# Repository Structure

This document defines the canonical top-level layout and governance boundaries for `open-incursion` (`0.1.0`).

## Root Files

### Essential Project & Governance Files
- `README.md` — Primary project overview, CLI/platform quickstart, and implemented vs. planned scope.
- `LICENSE` — Apache License 2.0.
- `SECURITY.md` — Vulnerability disclosure and security policy.
- `DOCUMENTATION_GOVERNANCE.md` — Document lifecycle (`ACTIVE -> REVIEWED -> SUPERSEDED -> ARCHIVED -> REMOVED`), categories, and ownership.
- `REPOSITORY_STRUCTURE.md` — This structural reference.

### Packaging & Git Configuration
- `pyproject.toml` — Python package metadata (`name = "open-incursion"`, `version = "0.1.0"`), `open-incursion` CLI entrypoint, and pytest configuration.
- `.gitignore` — Git ignore rules for local caches and build artifacts.

## Top-Level Directories

### Core Application, Security, Diagnostics & Tests
- `src/` — Primary Python source packages:
  - `src/open_incursion/` — CLI (`src/open_incursion/cli/`), web platform server (`src/open_incursion/platform/`), master orchestrator (`src/open_incursion/engine/`), MCP, memory, planning, providers, registries, review, security policy, and workflows.
  - `src/security/` — 19-control SaaS security baseline and deny-by-default RBAC debugger (`src/security/rbac_debugger/`).
  - `src/debugger/` — 15-component diagnostics, root-cause analysis, and regression verification.
- `tests/` — Automated pytest suites (`tests/test_platform_integration.py`, `tests/test_security_and_debugger.py`, `tests/test_cli_and_identity.py`).

### Agent Capabilities, Skills, MCP, Memory & Core Rules
- `agents/` — Native specialist agent specifications (`orchestrator.md`, `backend-agent.md`, `security-agent.md`, etc.).
- `skills/` — Reusable engineering skill definitions (`SKILL.md`) and audit utilities.
- `core/` — Tool-agnostic UI/UX core principles (`00-principles.md` through `09-failure-catalog.md`).
- `mcp/` — Standalone UI/UX MCP stdio server (`mcp/server.py`).
- `memory/` — Persistent memory subsystem structure and governance contracts.
- `assets/` — Branding and visual assets.

### Documentation & CI
- `.github/` — GitHub workflows and repository configuration.
- `docs/` — Structured documentation (`getting-started/`, `architecture/`, `cli/`, `integrations/`, `development/`, `security/`, `reports/`).
- `documentation/` — Categorized reference documentation (`security/`, `debugging/`, `engineering-references/`).

### Gitignored Local State & Caches
- `.pytest_cache/`, `__pycache__/`, `dist/`, `*.egg-info/` — Local runtime state and build/test caches (excluded by `.gitignore`).
