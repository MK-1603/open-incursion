# Database Debugging

`DatabaseDebugger` (`src/debugger/specialized.py`) diagnoses persistence, query, and Row-Level Security (RLS) defects across Open Incursion's SQLite/data layers and `src/security/database_rls.py` (`DatabaseRlsGuard`).

## Common Failure Classes

- **Unparameterized Query Violations:** `InputValidator` or `DatabaseRlsGuard` rejecting string-interpolated SQL.
- **Missing Tenant Predicate (RLS):** Queries lacking `tenant_id` scoping or attempting cross-tenant reads/writes.
- **Schema / Constraint Errors:** Missing tables/columns, lock contention (`SQLITE_BUSY`), or integrity constraint failures.
- **Migration Guard Blocks:** Unguarded destructive DDL (`DROP`, unbacked `ALTER`) flagged by migration safety checks.

## Diagnostic Workflow

Collect the sanitized query template (never raw secret values), tenant context, and exception trace, then route through `DatabaseDebugger` and `RootCauseAnalyzer` to verify whether the defect is in query construction, caller tenant propagation, or schema initialization.
