# License Compatibility Matrix

## Target Repository License

- **Repository:** `open-incursion-private`
- **License:** MIT License (`LICENSE`, Copyright (c) 2026 OpenClone Contributors)
- **Constraint:** All code in `open-incursion-private` is implemented in-house using Python 3.10+ stdlib (and existing declared dev/runtime dependencies). **No third-party source code is copied** from any external reference repository.

## External Reference Compatibility Table

| Repository | Observed License | SPDX / Identifier | OSI Approved | Compatible with MIT Codebase? | Risk Level | Policy Decision |
|---|---|---|---|---|---|---|
| `ethanplusai/sellbird` | GNU Affero General Public License v3.0 | `AGPL-3.0-only` | Yes (Copyleft) | **No** (strong network copyleft requires derivative works to be AGPL-3.0) | **High** | Clean-room architectural reference only; zero code reuse. |
| `mjmirza/app-store-compliance` | OpenRoots Agent License 2.3 | `LicenseRef-OpenRoots-ORA-2.3` | No (Tiered commercial / source-available) | **No** (revenue threshold & 0.5% Canopy tier terms conflict with MIT unrestricted redistribution) | **High** | Clean-room architectural reference only; zero code/data reuse. |
| `garrytan/gstack` | MIT License | `MIT` | Yes (Permissive) | **Yes** (requires preserving copyright & permission notice if code were reused) | **Low** | Clean-room architectural reference only; zero code reuse. |
| `joshsegatt/SeniorOS` | Apache License 2.0 | `Apache-2.0` | Yes (Permissive + Patent) | **Yes** (MIT -> Apache-2.0 compatible; requires license/notice preservation & patent terms if code were reused) | **Low** | Clean-room architectural reference only; zero code reuse. |

## Governance Rules

1. **Zero Copy Rule:** Even for MIT and Apache-2.0 references (`gstack`, `SeniorOS`), `open-incursion-private` implements its own clean-room Python 3.10+ stdlib modules (`src/security/`, `src/debugger/`, `src/open_incursion/`).
2. **AGPL-3.0 & ORA-2.3 Quarantine:** No code, prompts, datasets, or scripts from `sellbird` or `app-store-compliance` may be vendored, translated, or redistributed in this repository.
3. **Dependency Hygiene:** `src/security/dependency_scanner.py` and CI checks ensure no unexpected third-party or copyleft packages are introduced into `pyproject.toml` or `requirements-dev.txt`.
