# OpenClone 1.0.0 — Central Resource Management Architecture

OpenClone separates **read-only application resources** from **mutable user data** across all four execution modes (Source Checkout, Editable Install, Frozen PyInstaller `_MEIPASS`, and Installed Windows Application).

## 1. Central Resolver (`src/openclone/core/resources.py`)
- `get_bundle_root()`: Resolves `sys._MEIPASS` when frozen, or repository root in source/editable mode.
- `get_worker_contracts_dir()`: Resolves `framework/workforce/contracts` (`HANDOFF-CONTRACT.md`, `REVIEW-CONTRACT.md`, `WORK-UNIT-CONTRACT.md`).
- `get_worker_registry_dir()`: Resolves `src/openclone/workforce/registry/workers` (73 JSON definitions) with fallback to `framework/workforce/registry/workers`.
- `get_templates_dir()`: Resolves `src/openclone/templates` (20 canonical `.template.md` / `.template.yaml` files) with fallback to `framework/templates`.
- `get_blueprints_dir()`: Resolves `blueprints/`.

## 2. Application vs. User Data Boundary
| Category | Contents | Windows Location |
| :--- | :--- | :--- |
| **Application Resources (Read-Only)** | `openclone.exe`, `OpenClone-Terminal.exe`, `_MEIPASS` contracts, workers, templates, blueprints | `C:\Program Files\OpenClone` (All Users) or `%LOCALAPPDATA%\Programs\OpenClone` (Current User) |
| **User Configuration (Mutable)** | `config.json`, `desktop_settings.json`, encrypted credentials (`auth/`) | `%APPDATA%\OpenClone` (`OPENCLONE_CONFIG_DIR`) |
| **User Data (Mutable)** | Projects, sessions, memory, logs, caches | `%LOCALAPPDATA%\OpenClone` (`OPENCLONE_DATA_DIR`) |
