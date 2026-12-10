# External Reference Analysis: `ethanplusai/sellbird`

## Repository Metadata

| Field | Value |
|---|---|
| Repository | `ethanplusai/sellbird` |
| URL | https://github.com/ethanplusai/sellbird |
| Default Branch | `main` |
| License | GNU Affero General Public License v3.0 (`AGPL-3.0-only`) |
| Archived | `false` |
| Stars / Forks | 10,255 / 2,052 (observed 2026-12-10) |
| Created / Last Pushed | 2026-03-12 / 2026-12-09 |
| Maintenance Status | Active (recent commits, CI workflow in `.github/workflows/tests.yml`) |

## Purpose & Architecture

Sellbird (formerly Harvey) is an open-source autonomous outreach platform designed to run locally inside a user's AI coding/agent environment.

Observed structural components:
- **Core Python Runtime (`pyproject.toml`, `sellbird/`, `harvey/`):** Python `>=3.11` package using FastAPI (`fastapi>=0.115,<1`), Uvicorn, Pydantic v2, `httpx`, `aiosqlite`, `aiosmtplib`, `beautifulsoup4`, `dnspython`, and `playwright`.
- **MCP Integration:** Exposes/consumes Model Context Protocol tooling (`mcp>=2.3,<3`).
- **Credential & OS Integration:** Uses OS keyring (`keyring>=25,<26`) and optional desktop tray app (`pystray`, `Pillow` on macOS/Windows).
- **Agent Surfaces:** `prompts/`, `skills/`, `scripts/`, and `sellbird.yaml` configuration.
- **Human-in-the-Loop Gate:** Outbound email sending is gated on explicit user approval by default.

## Architectural Takeaways for Open Incursion

1. **Human Approval Gate for External Side Effects:** High-risk outbound actions (emailing external recipients, mutating external state) default to explicit human approval rather than silent autonomous execution.
2. **OS Keyring + Env Separation:** Avoids plaintext credential storage in repository config files (`sellbird.yaml` vs `keyring` / `.env.example`).
3. **MCP-Native Tooling:** Packages platform capabilities as MCP tools alongside a FastAPI/Uvicorn local server.

## Clean-Room & License Boundary

- **No code copied:** `ethanplusai/sellbird` is licensed under **AGPL-3.0-only**, which is a strong network-copyleft license incompatible with `open-incursion-private`'s **MIT** license.
- Only high-level architectural patterns (approval gates, local-first execution) are noted here.
