# OpenClone Module Dependency Map

| Module Layer | Package | Depends On | Depended On By |
|---|---|---|---|
| Runtime & Paths | `src.openclone.core.runtime_paths` | Python stdlib (`os`, `sys`, `pathlib`) | `src.openclone.__init__`, `src.openclone.config.env` |
| Configuration | `src.openclone.config.env` | `core.runtime_paths` | `cli`, `lifecycle_checks` |
| Security | `src.openclone.accounts.security` | `keyring` (opt), Win32 DPAPI | `accounts.chatgpt`, `accounts.openai_api`, `accounts.github` |
| Apps & Browser | `src.openclone.accounts.apps`, `browser` | `accounts.registry`, `accounts.security` | `accounts.commands`, `ai.browser`, `cli` |
| Terminal | `src.openclone.terminal.*` | `accounts.registry`, `lifecycle_checks` | `cli` |
| Intelligence | `src.openclone.intelligence.*`, `engineering.*` | `quality`, `harness` | `cli`, `shell`, `core.capability_verifier` |
| Validation | `src.openclone.core.modernization_validator` | `accounts`, `engineering`, `terminal`, `lifecycle_checks` | `tests/test_non_destructive_modernization.py` |
