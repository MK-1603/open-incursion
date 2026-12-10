# Packaging Architecture — OpenClone 1.0.0

- **CLI Spec:** `packaging/windows/openclone.spec` -> `openclone.exe`
- **Desktop Terminal Spec:** `packaging/windows/openclone_terminal.spec` -> `OpenClone-Terminal.exe`
- **Setup Wizard Spec:** `packaging/windows/openclone_setup.spec` -> `OpenClone-Setup-x64.exe`
- **Explicitly Bundled Resources:** `framework/`, `src/openclone/workforce/registry/workers/`, `src/openclone/templates/`, `blueprints/`, `skills/`, `catalog/`, `tokens/`, `VERSION`, `openclone.manifest.json`, `LICENSE`, `.env.example`.
- **Excluded:** `.git/`, `node_modules/`, `.venv/`, `__pycache__/`, `.pytest_cache/`.
