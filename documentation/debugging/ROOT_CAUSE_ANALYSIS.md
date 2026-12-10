# Root Cause Analysis

`src/debugger/root_cause.py` (`RootCauseAnalyzer`) prevents symptom-only patching by tracing failures back to their originating module and invariant violation.

## Methodology

1. **Symptom Normalization:** Capture the observed failure (exception type, HTTP 4xx/5xx, wrong RBAC decision, or test assertion).
2. **Call-Chain & Dependency Tracing:** Walk upstream through imports, configuration (`UrlConfig`, `SecretManager`), data layers (`DatabaseRlsGuard`), and orchestration (`MasterEngine`).
3. **Invariant Identification:** Pinpoint which contract was broken (e.g., missing tenant predicate, unvalidated redirect, stale session, or unpinned dependency).
4. **Cross-Module Attribution:** Explicitly separate the *symptom location* (where the error surfaced) from the *root cause location* (where the bad state or missing check originated).
5. **Evidence Output:** Produce a structured finding with `root_cause`, `contributing_factors`, `impact_summary`, and `recommended_fix`.
