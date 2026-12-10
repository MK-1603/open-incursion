# Database Security & Row-Level Security (RLS)

## Overview

Database access controls are implemented in `src/security/database_rls.py` (`DatabaseRlsGuard`) and `src/security/input_validation.py` (`InputValidator`).

## Controls

- **Parameterized Queries Only:** All SQL operations (including SQLite runtime/memory stores) must use bound parameters; string interpolation of user input into SQL statements is prohibited and flagged by `InputValidator`.
- **Row-Level Security (`DatabaseRlsGuard`):** Enforces tenant-scoped predicates (`WHERE tenant_id = ?`) on read, update, and delete operations so queries cannot return or mutate rows belonging to another tenant.
- **Schema & Migration Safety:** Destructive schema changes or unguarded migrations require explicit approval and rollback paths.
- **Secret Protection:** Database connection strings and encryption keys are never stored in source control or returned in API responses/error traces.
