# CLI Commands

The primary CLI entrypoint is `open-incursion` (with compatibility alias `open-incursion-platform` for launching the Platform server directly).

## Global Usage

```bash
open-incursion [--version] [subcommand] [options]
```

Running `open-incursion` with **no subcommand** starts the browser-first Platform HTTP server (`platform` behavior) with `--host 127.0.0.1`, `--port 8787`, and `--env development`.

### Global Options

- `--version`, `-V`: Print `Open Incursion 0.1.0` and exit.
- `--help`, `-h`: Show top-level help or subcommand help.

## Implemented Subcommands

| Subcommand | Category | Options | Description |
| :--- | :--- | :--- | :--- |
| `platform` | `platform` | `--host` (default `127.0.0.1`), `--port` (default `8787`), `--env` (`development`/`dev`/`production`/`prod`) | Start the browser-first Platform HTTP server, REST API, and SSE stream. |
| `version` | `core` | *(none)* | Print `Open Incursion 0.1.0`. |
| `status` | `diagnostics` | `--json`, `--workspace <path>` | Show workspace, git branch, agents/skills/workflows counts, MCP servers, security controls, and debugger components. |
| `doctor` | `diagnostics` | `--json`, `--workspace <path>` | Check Python version, platform, workspace existence, `git`/`node` availability, and `src.open_incursion`, `src.security`, `src.debugger` imports. |
| `agents` | `capabilities` | `--json`, `--workspace <path>` | List discovered agents in the workspace via `UnifiedRegistry`. |
| `skills` | `capabilities` | `--json`, `--workspace <path>` | List discovered skills in the workspace via `UnifiedRegistry`. |
| `workflows` | `capabilities` | `--json`, `--workspace <path>` | List discovered workflows in the workspace via `WorkflowService`. |
| `mcp` | `capabilities` | `--json`, `--workspace <path>` | Show Core MCP tools (`OpenIncursionCoreMcpServer`) and registered MCP server statuses. |
| `security` | `security` | `--json`, `--workspace <path>` | Run `SecurityReviewEngine` (19 SaaS controls) and `RbacDebugger` scenarios. |
| `debug` | `diagnostics` | `--json`, `--workspace <path>` | Print `MasterDebugger` 15-component overview. |

## Planned Subcommands (Not Yet Implemented)

The following subcommands are registered in `CommandRegistry` with `implemented=False`. Invoking them prints a `"not yet implemented"` notice and exits with status `1`:

- `init` — Initialize a new Open Incursion workspace or project
- `architecture` — Generate or inspect system architecture plans
- `develop` — Run guided development planning workflows
- `review` — Run independent code and plan reviews
- `integrations` — Manage AI provider and external tool integrations
- `memory` — Query and manage authoritative project memory
- `projects` — Manage tracked Open Incursion projects
- `repositories` — Inspect read-only repository audit targets
- `config` — View and validate Open Incursion configuration
- `test` — Run verification and regression test suites
- `deploy` — Prepare deployment readiness checks
