# Context, Memory & State Architecture (`harness/`, `memory/`, `loop/`, `runtime/`)

- **Context Manager (`src/openclone/harness/context_manager.py`):** Token-budgeted `ContextSlice` management (`task`, `agent`, `memory`, `history`) with pinned-slice preservation and automatic eviction.
- **Memory Manager (`src/openclone/memory/`):** `MemoryManager` coordinates `SQLiteMemoryAdapter` (`.openclone/memory.sqlite3`), `MarkdownVaultAdapter`, `MemoryRetrievalEngine`, `MemoryConsolidationEngine`, `MemoryContextBuilder`, and `MemorySecurityGuard`, connected to `HarnessEngine.attach_memory_context()`.
- **State Manager (`src/openclone/loop/state_manager.py`, `harness/environment.py`, `runtime/workforce.py`):** Durable loop checkpoints, harness rollback snapshots, and hash-chained SQLite `Ledger`.
