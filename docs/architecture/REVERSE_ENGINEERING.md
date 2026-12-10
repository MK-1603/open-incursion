# Reverse Engineering Architecture (`src/openclone/reverse_engineering/`)

- **`ReverseEngineeringEngine` (`engine.py`):** Orchestrates 7 polyglot inspectors (`RepositoryInspector`, `ManifestInspector`, `AstInspector`, `DataModelInspector`, `ApiRouteInspector`, `SecurityInspector`, `ArchitectureGraphInspector`) across `LEVEL_1_STATIC` and human-approved `LEVEL_2_RUNTIME` / `LEVEL_3_DEEP`.
- **Incremental Scanning (`analyze_incremental()`):** Tracks file SHA-256 hashes in `.openclone/re_cache.json` to report changed/unchanged/removed files and cache hits.
- **Structured Answers (`summarize_engineering_answers()`):** Answers repository contents, architecture, module dependencies, entrypoints, technologies, missing items, broken findings, and upgrade targets.
