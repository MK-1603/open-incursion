---
id: uiux-audit
name: uiux-audit
version: 1.0.0
description: Evidence-driven UI/UX audit skill executing 25 specialized auditors, optional Playwright/axe/Lighthouse probes, 0-100 scoring, critical a11y hard-fails, and bounded repair loops.
precedence: 11
maturity: L5_VERIFIED
---

# UI/UX Audit Skill (`uiux-audit`)

## Purpose
Runs deterministic UI/UX audits against HTML/CSS artifacts and emits machine-readable `findings.json` and human-readable `report.md`.

## Execution
```bash
python skills/uiux-audit/scripts/run_audit.py --target examples/anvil-school --out-dir audit-out
```

## Scoring & Hard-Fail Rules
- Runs all 25 auditors in `src/open_incursion/uiux/auditors.py` (`ALL_SPECIALIZED_AUDITORS`).
- Computes overall score `0-100` (mean auditor score).
- **HARD FAIL:** Any `critical` accessibility finding (`wcag-*`, `focus-visible-missing`, `outline-suppressed`, `clickable-div-span`, `img-missing-alt`, `unlabeled-form-control`, `zoom-disabled-meta`) forces `passed: false` regardless of numeric score.
- **Bounded Repair Loop:** Up to `5` iterations targeting threshold `>= 90` with `0` critical findings.
- **Browser Runtime Honesty:** Probes for Playwright, Axe, and Lighthouse; if unavailable in the environment, marks live-DOM/CWV runtime checks `PARTIAL` (`static_fallback`) and never fabricates browser results.

## Changelog
- `1.0.0`: Initial release with 25 auditors, 10 broken-HTML evals, rubrics, checklists, and `run_audit.py`.
