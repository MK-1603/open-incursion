---
id: reverse-engineering
name: reverse-engineering
version: 2.2.0
category: architecture
description: Polyglot static & authorized runtime repository discovery, AST/import/call graph mapping, SQL/ORM & REST route reconstruction, security scan, and debt analysis.
precedence: 7
maturity: L5_VERIFIED
---

# Reverse Engineering Skill (`reverse-engineering`)

**Version:** `2.2.0` | **Category:** `architecture` | **Precedence:** `7` | **Maturity:** `L5_VERIFIED`  
**Catalogue Reference:** `docs/engineering-coverage/CATALOGUE.md` (`SPECIFICATIONS/52-reverse-engineering.md`)

## 1. Purpose
Inspects existing/brownfield repositories (`src.open_incursion.reverse_engineering.ReverseEngineeringEngine`) to extract file/language inventory, package managers, entrypoints, dependencies, AST symbols, import & call graphs, dead-code/duplicate blocks, SQL/ORM schemas, REST API routes, security risks, and C4 Markdown dossiers before modification.

## 2. Trigger Conditions
- **Triggers:** `reverse engineering`, `reverse-analyze`, `brownfield`, `existing codebase`, `codebase discovery`, `ast analysis`, `import graph`, `technical debt`, `inspect repo`
- **Negative Triggers:** `greenfield-empty`

## 3. Required Inputs
- Target repository root path (`workspace_root`).
- Explicit `ExecutionLevel` (`LEVEL_1_STATIC`, `LEVEL_2_RUNTIME`, `LEVEL_3_DEEP`) and `human_approved: bool` for runtime/deep analysis.

## 4. Required Tools
- `src.open_incursion.reverse_engineering.ReverseEngineeringEngine`
- Inspectors: `RepositoryInspector`, `ManifestInspector`, `AstInspector`, `DataModelInspector`, `ApiRouteInspector`, `SecurityInspector`, `ArchitectureGraphInspector`
- `REAReverseEngineeringEngine` (authorized artifact header & string extraction)

## 5. Execution Workflow
1. Default to `LEVEL_1_STATIC` (read-only path-confined static inspection).
2. Discover files, languages, build configs, package managers, and dependencies.
3. Parse AST symbols, cyclomatic complexity, Python import graphs, call edges, dead-code candidates, and duplicate blocks.
4. Reconstruct SQL/ORM entities, migrations, REST routes (with auth hints), and security risks.
5. Render C4 Mermaid diagram and evidence-backed Markdown reconstruction report (`render_markdown_report`).

## 6. Security Requirements
- Strict path confinement inside `workspace_root`.
- `LEVEL_2_RUNTIME` and `LEVEL_3_DEEP` raise `PermissionError` unless `human_approved=True`.
- `REAReverseEngineeringEngine` requires valid SHA-256 authorization digest (`len >= 16`) and never claims unparsed binary disassembly.

## 7. Failure Handling
- Syntax/parse issues in individual files are skipped cleanly with diagnostics recorded in `unknowns_and_limitations`.
- Unauthorized runtime level raises `PermissionError` immediately.

## 8. Verification Requirements
- All evidence refs contain valid source paths and timestamps.
- Coverage statuses (`COMPLETE`, `PARTIAL`, `NOT_SUPPORTED`, `NOT_EXECUTED`) accurately reflect actual parsed languages.

## 9. Output Format
`AsIsArchitectureReport` JSON (`to_dict()`) and full Markdown architecture report (`render_markdown_report()`).

## 10. Completion Criteria
- Architecture topology, dependencies, endpoints, entities, debt, security findings, and unknowns documented with zero fabricated claims.
