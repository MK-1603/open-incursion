# Engineering Baseline Report

**Status:** `ACTIVE`  
**Repository:** `open-incursion-private` (OpenClone / AISDF Platform)  
**Consolidation Date:** 2026-12-10  
**Scope:** Consolidated baseline of OpenClone historical audits, release/infrastructure reports, security & RBAC controls, debugger engine, and unresolved risks.

---

## 1. Executive Summary

This document consolidates the engineering baseline from OpenClone historical audit, release, and infrastructure reports (`AUDIT/OPENCLONE_BASELINE_AUDIT.md`, `docs/audit/OPENCLONE_FINAL_AUDIT_REPORT.md`, `docs/audit/OPENCLONE_IMPLEMENTATION_STATUS.md`, `docs/audit/OPENCLONE_TECHNICAL_DEBT.md`, `docs/reports/OPENCLONE_3_1_INFRASTRUCTURE_REPORT.md`) together with the verified security, debugger, and platform integration deliverables (`reports/SECURITY_AUDIT_REPORT.md`, `reports/19_POINT_SECURITY_VALIDATION.md`, `reports/REMAINING_SECURITY_RISKS.md`, `reports/DEBUGGER_VALIDATION_REPORT.md`, `reports/FINAL_ENGINEERING_REPORT.md`).

All unresolved security findings, sandbox boundaries, and historical technical debt items are preserved in Sections 4 and 5 without omission.

---

## 2. Historical Architectural Decisions & Invariants

1. **Zero-Dependency Core (`pyproject.toml`):**
   - Core package `openclone` targets Python `>=3.10` with `dependencies = []` (stdlib-only runtime).
   - Canonical package root remains `openclone` / `src/openclone`, with `open-incursion-platform = "src.open_incursion.platform.server:main"` as the platform server entrypoint and `aisdf` preserved as a legacy CLI alias.
2. **Deterministic Local Control Plane:**
   - Task lifecycle follows the formal finite state machine (`DRAFT -> PLANNED -> APPROVED -> READY -> RUNNING -> SUCCEEDED/FAILED`) with SHA-256 plan/approval binding and a hash-chained SQLite audit ledger.
   - `SandboxExecutor` enforces `shell=False`, `stdin=subprocess.DEVNULL` (preventing Windows `[WinError 6]` invalid handle errors), workspace path confinement, shell metacharacter rejection, and secret-bearing environment variable stripping.
3. **Canonical Worker & Contract Separation:**
   - Runtime worker definitions live in `src/openclone/workforce/registry/workers/` (73 JSON definitions, including `project-intelligence-architect.json`), while normative worker contracts (`HANDOFF-CONTRACT.md`, `REVIEW-CONTRACT.md`, `WORK-UNIT-CONTRACT.md`) live in `framework/workforce/contracts/`.
4. **Windows Packaging & Install Scope:**
   - Per-user installs target `%LOCALAPPDATA%\Programs\OpenClone` (`scope="user"`) without UAC elevation; machine-wide `C:\Program Files\OpenClone` (`scope="machine"`) requires administrator elevation.
5. **Clean-Room External Reference Policy:**
   - Four external repositories were inspected read-only for architectural reference (`ethanplusai/sellbird` `AGPL-3.0-only`, `mjmirza/app-store-compliance` `LicenseRef-OpenRoots-ORA-2.3`, `garrytan/gstack` `MIT`, `joshsegatt/SeniorOS` `Apache-2.0`). Zero third-party code was copied; the repository remains MIT-licensed.

---

## 3. Verified Capability Baseline

| Domain | Modules / Deliverables | Baseline Status | Observed Evidence |
| :--- | :--- | :--- | :--- |
| **Core Orchestration & Harness** | `UniversalMasterOrchestrator`, `HarnessEngine`, `LoopController`, `ReverseEngineeringEngine`, `MemoryManager`, `QualityEvaluator`, `OpenCloneMCPServer` | `VERIFIED` (Historical) | Historical full suite: `880 passed, 0 failed, 0 warnings` (2026-12-06); `tools/validate_repository.py` 6/6 gates; `tools/scan_secrets.py` 0 secrets across 3,736 tracked files. |
| **Application Infrastructure (3.1)** | `src/openclone/infra/` (`database.py`, `auth.py`, `storage.py`, `services.py`, `intelligence.py`) | `IMPLEMENTED` | Stdlib-backed local/SQLite/in-memory implementations complete; live external cloud probes (`DATABASE_URL`, `CLOUDINARY_URL`, `RESEND_API_KEY`, `UPSTASH_REDIS_REST_URL`) require user credentials (`NOT_CONFIGURED`). |
| **19-Point SaaS Security Controls** | `src/security/` (`controls_19.py`, `auth.py`, `authz.py`, `tenant_isolation.py`, `database_rls.py`, `api_security.py`, `input_validation.py`, `rate_limiter.py`, `cors_csrf_ssrf.py`, `file_security.py`, `webhook_security.py`, `secret_manager.py`, `session_security.py`, `audit_logger.py`, `dependency_scanner.py`, `headers.py`, `monitoring.py`) | `18/19 VERIFIED`, `1 PARTIALLY IMPLEMENTED` | `SecurityReviewEngine.evaluate_all_controls()` returns 18 `VERIFIED`, 1 `PARTIALLY IMPLEMENTED` (`C16`), 0 `FAILED`, 0 `NOT IMPLEMENTED`. `SecretManager.scan_directory()` reports 0 hardcoded secret literals across `src/`, `tests/`, `reports/`, `documentation/`. |
| **RBAC Debugger** | `src/security/rbac_debugger/` (`matrix.py`, `debugger.py`) | `VERIFIED` | Deny-by-default `ROLE_PERMISSION_MATRIX`; `RbacDebugger.run_all_scenarios()` passes `12/12` escalation, IDOR, cross-tenant, and agent-bypass scenarios. |
| **AI Review Deterministic Gate** | `SecurityReviewEngine.validate_ai_review()` | `VERIFIED` | Optional AI-assisted security review via `UnifiedProviderRouter` is deterministically cross-checked against `evaluate_all_controls()` and `RbacDebugger.run_all_scenarios()`. |
| **15-Component Debugger Engine** | `src/debugger/` (`MasterDebugger`, 12 specialized domain debuggers, `RootCauseAnalyzer`, `RegressionVerificationEngine`) | `VERIFIED` | Controlled `PatchProposal` approval gate blocks destructive/production/high-risk edits (`BLOCKED_APPROVAL_REQUIRED`) until approved; `RegressionVerificationEngine` runs `pytest` with `shell=False`. |
| **Unified Platform UI & REST API** | `src/open_incursion/engine/master.py`, `src/open_incursion/platform/server.py` | `VERIFIED` | Security & Debugger sections integrated into `PlatformServer` with 7 REST endpoints (`/api/v1/security/overview`, `/controls`, `/rbac`, `/ai-review`; `/api/v1/debugger/overview`, `/sessions`, `/diagnose`). |
| **Platform & Security/Debugger Tests** | `tests/test_open_incursion_platform.py` (3 tests), `tests/test_security_and_debugger.py` (11 tests) | `VERIFIED` | `14 passed in 6.05s` (2026-12-10, verified by `verifier-2`). |

---

## 4. Unresolved Security Findings & Known Boundaries

These findings remain open and MUST NOT be suppressed or removed until remediated and re-verified:

| ID | Severity | Control / Area | Evidence & Description | Required Remediation |
| :--- | :--- | :--- | :--- | :--- |
| **`R-01`** | `Medium` | `C16` (`PARTIALLY IMPLEMENTED`) | `DependencyScanner.scan_workflows()` detected **31** `uses:` references in `.github/workflows/` (`extension-ci.yml`, `release.yml`, `security.yml`, `tests.yml`, `uiux-evals.yml`, `wheel-smoke-test.yml`) using mutable tags (`@v4`, `@v5`, `@release/v1`) instead of 40-character commit SHAs. | Pin every third-party GitHub Action in `.github/workflows/*.yml` to an immutable 40-character commit SHA. |
| **`R-02`** | `Low` | `C16` (`PARTIALLY IMPLEMENTED`) | `DependencyScanner.scan_manifests()` flagged unpinned version ranges `jsonschema>=4.21,<5` and `pytest>=8,<10` in `requirements-dev.txt`. | Commit exact `==` pins or a hash-pinned lockfile for CI environments. |
| **`R-03`** | `Informational` | `C07`, `C12`, `C14` | Default `SlidingWindowRateLimiter`, `SessionManager`, and `WebhookSecurityVerifier` store state in process memory (sufficient for single-node local execution; multi-node SaaS requires shared Redis/PostgreSQL). | Back rate-limit, session, and replay caches with a shared store before multi-node deployment. |
| **`BOUNDARY-01`** | `Known Boundary` | `SandboxExecutor` | `SandboxExecutor` provides `OS_SUBPROCESS_CONFINED` execution, not OS container or VM isolation. | Execute untrusted third-party code inside an external container/VM sandbox. |
| **`BOUNDARY-02`** | `Known Boundary` | External Cloud Providers | Live cloud LLM inference (`mie/providers/`) and managed cloud infrastructure probes are unverified in offline sandboxes without API credentials. | Run live integration probes only in credentialed staging environments. |

---

## 5. Historical Technical Debt Register

Preserved from `docs/audit/OPENCLONE_TECHNICAL_DEBT.md` and `docs/audit/OPENCLONE_FINAL_AUDIT_REPORT.md`:

| Debt ID | Area | Description | Severity |
| :--- | :--- | :--- | :--- |
| **`DEBT-01`** | Documentation Drift | Historical `PROGRESS.md` and `HANDOFF.md` referenced `oc_cli.py`, `cli_oc/`, and `openclone.spec` which are absent on disk (`dist/` is empty). | `HIGH` |
| **`DEBT-02`** | Version Drift | `VERSION` and `pyproject.toml` declare `1.0.0`, while historical docs reference `2.0.0`, `2.2.0`, `2.3.0`, and `3.1.0`. | `MEDIUM` |
| **`DEBT-03`** | Skill Directory Drift | `skills/` and `framework/skills/` had unsynchronized skill directories (48 vs 38 reported in historical audit). | `MEDIUM` |
| **`DEBT-04`** | Overlapping Packages | Functional overlap between `src/openclone/engineering/` and `src/openclone/intelligence/`, and between `src/openclone/integrations/` and `src/openclone/connectors/`. | `MEDIUM` |
| **`DEBT-05`** | Dual Audit Folders | Legacy `docs/audits/` coexists with `docs/audit/` and root `AUDIT/`. | `LOW` |
| **`DEBT-06`** | Legacy Shims | `runtime/openclone_runtime/` and `.aisdf/` remain for backward compatibility. | `LOW` |
