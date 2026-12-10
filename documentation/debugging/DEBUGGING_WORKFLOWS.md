# Debugging Workflows

Every debugging session orchestrated by `MasterDebugger` follows a deterministic, evidence-backed lifecycle:

1. **Problem Detection:** Ingest error payload, failing test output, HTTP trace, or security alert.
2. **Specialist Classification:** Route to the matching specialized debugger(s) (e.g., `ApiDebugger`, `DatabaseDebugger`, `AgentDebugger`, `SecurityDebugger`).
3. **Diagnostic Evidence Collection:** Gather sanitized logs, stack frames, configuration state, and affected file paths (with secrets redacted).
4. **Safe Reproduction:** Reproduce the issue in an isolated/non-destructive context without mutating production data.
5. **Root Cause Analysis (`RootCauseAnalyzer`):** Distinguish upstream cause from downstream symptom across module boundaries.
6. **Impact Explanation & Fix Recommendation:** Document affected components, blast radius, and minimal fix options.
7. **Controlled Patch Proposal:** Generate a scoped patch proposal. **Destructive or production-impacting changes require explicit human approval** before application.
8. **Regression Verification (`RegressionVerificationEngine`):** Run targeted tests and regression suites after the final edit; emit a verification report only when checks pass.
