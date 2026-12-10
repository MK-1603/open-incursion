# Development Setup

This guide covers setting up a local development environment for Open Incursion `0.1.0`.

## Requirements

- Python `>= 3.10`
- `pytest >= 7.0` (installed via the `[dev]` extra)

## Repository Layout

Active source and test directories:
- `src/open_incursion/` — Core orchestrator, planning, memory, review, MCP, providers, monitoring, config, security policy, CLI, and platform server.
- `src/security/` — 19 SaaS security controls (`controls_19.py`), RBAC debugger (`src/security/rbac_debugger/`), and security guards.
- `src/debugger/` — 15-component debugger (`MasterDebugger`, specialized debuggers, root-cause analyzer, and regression verifier).
- `tests/` — Pytest test suite (`testpaths = ["tests"]`, `pythonpath = ["."]`).

## Setup Steps

1. Clone the repository and enter the project directory:

   ```bash
   git clone https://github.com/open-incursion/open-incursion.git
   cd open-incursion
   ```

2. Create and activate a virtual environment (recommended):

   ```bash
   python -m venv .venv
   # Linux/macOS:
   source .venv/bin/activate
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   ```

3. Install in editable mode with development dependencies:

   ```bash
   python -m pip install -e ".[dev]"
   ```

4. Verify bytecode compilation and tests:

   ```bash
   python -m compileall -q src
   python -m pytest -v
   ```

## Environment Variables for Credentials

Open Incursion stores **only environment variable references** (`env://VAR_NAME`) in `CredentialManager` and never persists raw secrets. To test provider or MCP authentication locally, export the relevant environment variable in your shell rather than hardcoding secrets in config or memory records.
