# Quickstart

This guide starts the browser-first Open Incursion Platform server and verifies the live REST API and Server-Sent Events (SSE) stream.

## 1. Start the Platform Server

Launch the platform server with the default host (`127.0.0.1`) and port (`8787`):

```bash
open-incursion
```

Or explicitly invoke the `platform` subcommand (or compatibility alias `open-incursion-platform`):

```bash
open-incursion platform --host 127.0.0.1 --port 8787 --env dev
```

When running, the server prints:

```text
Open Incursion Platform listening on http://127.0.0.1:8787/
```

Open `http://127.0.0.1:8787/` in your browser to access the 14-section Platform UI (`Dashboard`, `Agents`, `Skills`, `Workflows`, `Integrations`, `MCP`, `Projects`, `Repositories`, `Memory`, `Automation`, `Monitoring`, `Configuration`, `Security & Debugger`, and `Execution History`).

## 2. Check Platform Health

In a separate terminal, query `/api/v1/health`:

```bash
curl http://127.0.0.1:8787/api/v1/health
```

This returns JSON with `"status": "ok"`, a UTC timestamp, active connection health records (including `open_incursion_core_mcp`), and `recent_events_count`.

## 3. Inspect Platform Overview & Subsystems

Query the unified overview or individual subsystem endpoints:

```bash
curl http://127.0.0.1:8787/api/v1/overview
curl http://127.0.0.1:8787/api/v1/mcp/core
curl http://127.0.0.1:8787/api/v1/providers
curl http://127.0.0.1:8787/api/v1/security/overview
curl http://127.0.0.1:8787/api/v1/debugger/overview
```

## 4. Stream Real-Time Events (SSE)

To test a single SSE snapshot event and close immediately:

```bash
curl "http://127.0.0.1:8787/api/v1/events?once=1"
```

Omit `?once=1` to keep the SSE stream open with 15-second heartbeats.

## Next Steps

- [First Project](first-project.md) — Execute planning and independent review via the REST API or Python.
- [CLI Commands](../cli/commands.md) — Explore all available CLI subcommands.
