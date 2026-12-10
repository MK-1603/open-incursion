# Documentation Governance Policy

**Status:** `ACTIVE`  
**Owner:** Platform & Governance Maintainers  
**Applies To:** All Markdown, specification, audit, and report artifacts in `open-incursion-private` (complementing `docs/architecture/DOCUMENTATION_GOVERNANCE.md` and `GOVERNANCE.md`).

---

## 1. Report & Document Lifecycle

Every report, audit, and specification in the repository MUST carry an explicit lifecycle state and follow this forward-only progression:

```text
ACTIVE ──► REVIEWED ──► SUPERSEDED ──► ARCHIVED ──► REMOVED
```

| State | Meaning | Requirements & Permitted Actions |
| :--- | :--- | :--- |
| **`ACTIVE`** | Current, authoritative documentation reflecting live code, tests, or active policy. | Maintained alongside code changes; referenced by `README.md`, `AGENTS.md`, and CI checks. |
| **`REVIEWED`** | Verified against source code and test output at a recorded date/milestone. | Must include verification date and scope; transitions back to `ACTIVE` on update or to `SUPERSEDED` when replaced. |
| **`SUPERSEDED`** | Replaced by a newer canonical report or consolidated baseline (e.g., `docs/reports/engineering-baseline.md`). | Must include a banner linking to the superseding document. Cannot be cited as current operational truth. |
| **`ARCHIVED`** | Historical record preserved for auditability and provenance under `docs/archive/` or `archive/`. | Read-only. Excluded from active instruction loading and live engineering prompts. |
| **`REMOVED`** | Deleted from the repository. | Permitted **only** after `ARCHIVED` review confirms: (1) zero active inbound references, (2) zero unresolved security findings, and (3) explicit maintainer approval. |

### Non-Deletion Invariant
- **Never delete source code or unresolved security findings.** Any open risk (e.g., `R-01`, `R-02`, `R-03` in `reports/REMAINING_SECURITY_RISKS.md`) or open technical debt item (`DEBT-01`..`DEBT-06`) MUST be migrated into `docs/reports/engineering-baseline.md` and `reports/REMAINING_SECURITY_RISKS.md` before any historical report transitions to `SUPERSEDED` or `ARCHIVED`.

---

## 2. Document Categories & Canonical Locations

| Category | Canonical Location(s) | Purpose | Lifecycle Expectation |
| :--- | :--- | :--- | :--- |
| **Root Governance & Entrypoints** | `README.md`, `AGENTS.md`, `AGENT.md`, `GOVERNANCE.md`, `SECURITY.md`, `DOCUMENTATION_GOVERNANCE.md`, `REPOSITORY_STRUCTURE.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SUPPORT.md`, `PROJECT.md` | Repository entrypoints, safety contracts, contributor rules, and governance. | `ACTIVE` (preserved at root). |
| **Architecture & Instruction Specs** | `docs/architecture/` (including `docs/architecture/instruction-governance.md`) | Module boundaries, packaging invariants, and instruction precedence. | `ACTIVE` / `REVIEWED`. |
| **Consolidated & Current Reports** | `docs/reports/engineering-baseline.md`, `reports/SECURITY_AUDIT_REPORT.md`, `reports/19_POINT_SECURITY_VALIDATION.md`, `reports/REMAINING_SECURITY_RISKS.md`, `reports/DEBUGGER_VALIDATION_REPORT.md`, `reports/FINAL_ENGINEERING_REPORT.md`, `reports/LICENSE_COMPLIANCE_REPORT.md` | Authoritative engineering, security, debugger, and license baselines. | `ACTIVE` / `REVIEWED`. |
| **Domain Engineering Docs** | `documentation/security/`, `documentation/debugging/`, `documentation/engineering-references/` | Deep-dive operational guides and clean-room external reference analyses. | `ACTIVE` / `REVIEWED`. |
| **Live LLM Context vs. Catalogues** | `docs/knowledge/` (`< 12 KB`) vs. `docs/knowledge-catalogues/`, `docs/reference/` | Fast MCP prompt context (`docs/knowledge/`) vs. comprehensive reference catalogues. | `ACTIVE`. |
| **Tool-Specific Instruction Adapters** | `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/uiux.mdc`, `.github/copilot-instructions.md`, `.rules`, `CONVENTIONS.md` | Machine-generated adapters built by `tools/build_adapters.py`. | `ACTIVE` (auto-generated). |
| **Historical Archive** | `docs/archive/` (including `docs/archive/openclone/`), `archive/` | Historical release reports, legacy audits, blueprints, and past prompts. | `SUPERSEDED` / `ARCHIVED`. |

---

## 3. Ownership & Review Responsibilities

| Document Area | Designated Owner | Review Trigger |
| :--- | :--- | :--- |
| `AGENTS.md`, `AGENT.md`, `GOVERNANCE.md`, `DOCUMENTATION_GOVERNANCE.md` | Platform & Governance Maintainers | Any workflow, policy, or precedent change. |
| `docs/architecture/instruction-governance.md` & `tools/build_adapters.py` | Architecture & Tooling Maintainers | Any change to supported AI tools, adapter tiers, or precedence. |
| `docs/reports/engineering-baseline.md` | Engineering Baseline Owner | Milestone releases, security baseline updates, or debt closure. |
| `reports/*SECURITY*`, `reports/REMAINING_SECURITY_RISKS.md`, `documentation/security/` | Security Maintainers | Any change to `src/security/`, CI pinning (`C16`), or threat model. |
| `reports/DEBUGGER*`, `documentation/debugging/` | Debugger Maintainers | Any change to `src/debugger/` or approval/regression gates. |
| `documentation/engineering-references/`, `reports/LICENSE_COMPLIANCE_REPORT.md` | Legal & Reference Reviewers | Addition or update of external clean-room references. |
| `docs/archive/*`, `archive/*` | Repository Hygiene Maintainers | Periodic archival of `SUPERSEDED` root/legacy reports. |

---

## 4. Consolidation & Archival Checklist

Before moving any historical report to `docs/archive/`:
1. Confirm all unique architectural decisions, test baselines, and unresolved security findings are captured in `docs/reports/engineering-baseline.md` or `reports/REMAINING_SECURITY_RISKS.md`.
2. Mark the archived document's status as `ARCHIVED` (or `SUPERSEDED`) with a pointer to the canonical replacement if modified, or record the move in `CLEANUP_CHANGELOG.md`.
3. Verify no active code, test, or CI script breaks (`python tools/validate_repository.py` and `python -m pytest tests/ -q`).
