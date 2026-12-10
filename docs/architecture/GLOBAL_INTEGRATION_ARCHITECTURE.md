# Global Integration Architecture (`global/`)

The `global/` directory is an independent **host-wide registration and installation subsystem**, distinct from `adapters/` (protocol/IDE translation) and `integrations/` (service API/OAuth clients):

- `global/core/`: Global instructions (`OPENCLONE-GLOBAL.md`) and default global config (`config.default.yaml`).
- `global/hosts/`: Host-specific registration descriptors for `antigravity`, `chatgpt`, `claude-code`, `codex`, `cursor`, `vscode`, and `generic-mcp`.
- `global/installer/`: Cross-platform global registration scripts (`install-global.cmd`, `install-global.sh`, `uninstall-global.cmd`, `uninstall-global.sh`, `verify-global.py`).
- `global/docs/`: `GLOBAL-PLUGIN-INSTALLATION.md` and `HOST-COMPATIBILITY.md`.
