# External Reference Analysis: `mjmirza/app-store-compliance`

## Repository Metadata

| Field | Value |
|---|---|
| Repository | `mjmirza/app-store-compliance` |
| URL | https://github.com/mjmirza/app-store-compliance |
| Default Branch | `main` |
| License | OpenRoots Agent License 2.3 (`LicenseRef-OpenRoots-ORA-2.3`) + `NOTICE` |
| Archived | `false` |
| Stars / Forks | 11,705 / 870 (observed 2026-12-10) |
| Created / Last Pushed | 2026-06-06 / 2026-12-05 |
| Maintenance Status | Active (recent commits, CI workflow in `.github/workflows/ci.yml`) |

## Purpose & Architecture

`mjmirza/app-store-compliance` is an open playbook and pre-submission compliance guard for Apple App Store and Google Play submissions, explicitly framing what automated scans can prove versus what still requires human review.

Observed structural components:
- **Multi-Agent Distribution:** Includes `.agents/`, `.claude-plugin/`, `.codex-plugin/`, `agent-os/`, `skills/`, and `templates/`.
- **Structured Compliance Data:** `data/`, `references/`, `directory/`, and `docs/` containing documented rejection patterns, privacy manifest / Data safety checks, and tracked regulatory deadlines (e.g., EU AI Act, DSA, COPPA).
- **Deterministic Verification Scripts (`scripts/`):** Python and shell scripts with paired test scripts (e.g., `accessibility-audit.py` / `accessibility-audit-test.sh`, `deadline-checker.py` / `deadline-checker-test.sh`, `metadata-audit.py` / `metadata-audit-test.sh`, `monitor-ai-policy.py`, `fleet-sweep.py`).
- **Evaluation & Guardrails:** `evals/` (`eval-scorecard.py`), `.citation-allowlist`, `.banned-words-allow`.

## Architectural Takeaways for Open Incursion

1. **Epistemic Honesty in Automated Audits:** Explicitly distinguishes between what deterministic checks can prove and what requires human judgment — matching Open Incursion's truthful control-status model (`IMPLEMENTED`, `VERIFIED`, `PARTIALLY IMPLEMENTED`, `NOT IMPLEMENTED`).
2. **Paired Deterministic Scripts + Tests:** Each compliance check has a standalone deterministic script and an accompanying test script, preventing LLM-only hallucinated compliance claims.
3. **Allowlist & Citation Hygiene:** Uses explicit allowlists (`.citation-allowlist`, `.banned-words-allow`) to keep automated checks predictable.

## Clean-Room & License Boundary

- **No code or data copied:** `OpenRoots Agent License 2.3` is a tiered source-available license (Root tier free <= USD 20M annual revenue; Canopy tier 0.5% revenue share above threshold) and is not OSI-permissive. No assets, rules, or scripts may be copied into MIT-licensed `open-incursion-private`.
