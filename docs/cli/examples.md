# CLI Examples

Common usage examples for the `open-incursion` CLI (`0.1.0`).

## Check Version & Environment Health

```bash
open-incursion --version
# Output: Open Incursion 0.1.0

open-incursion version
# Output: Open Incursion 0.1.0

open-incursion doctor
open-incursion doctor --json
```

## Launch the Browser-First Platform Server

Start on the default address (`http://127.0.0.1:8787/`):

```bash
open-incursion
```

Bind to a custom port or production URL environment:

```bash
open-incursion platform --host 127.0.0.1 --port 9000 --env dev
```

Or use the compatibility alias:

```bash
open-incursion-platform --host 127.0.0.1 --port 8787 --env dev
```

## Inspect Workspace Status & Capabilities

```bash
open-incursion status
open-incursion status --json --workspace /path/to/repo

open-incursion agents --json
open-incursion skills --json
open-incursion workflows --json
```

## Inspect MCP, Security, and Debugger Diagnostics

```bash
open-incursion mcp --json
open-incursion security --json
open-incursion debug --json
```
