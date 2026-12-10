# Audit Schema, Scoring & Repair Loop

- **Runner:** Execute `python tools/run_audit.py --target <dir>` (or MCP `audit_page`).
- **Finding Schema:** `{rule, severity, selector, evidence, fix, wcag_ref}`.
- **Scoring & Gate:** Mean score across 25 auditors (`0–100`). Any `critical` accessibility finding triggers an immediate **HARD FAIL** regardless of numeric score.
- **Bounded Repair Loop:** Fix findings and re-audit until `score >= 90` and `0` criticals (max `5` iterations), then report remaining gaps honestly.
- **No-Shell Environments (Web Chatbots):** Output the verification checklist and explicitly state: `Automated audit was NOT executed.`
