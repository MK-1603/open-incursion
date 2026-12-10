# External Reference Analysis: `garrytan/gstack`

## Repository Metadata

| Field | Value |
|---|---|
| Repository | `garrytan/gstack` |
| URL | https://github.com/garrytan/gstack |
| Default Branch | `main` |
| License | MIT License (Copyright (c) 2026 Garry Tan) + `NOTICE.md` |
| Archived | `false` |
| Stars / Forks | 143,343 / 21,318 (observed 2026-12-10) |
| Created / Last Pushed | 2026-03-11 / 2026-12-10 |
| Maintenance Status | Active (pushed 2026-12-10; GitHub Actions, `.gitlab-ci.yml`, `.osv-scanner.toml`) |

## Purpose & Architecture

`garrytan/gstack` provides role-based workflow skills, destructive-command guards, browser QA, and evidence-carrying PR workflows for coding agents (Claude Code, Codex CLI, and peers).

Observed structural components:
- **Workflow Role Skills:** `SKILL.md.tmpl`, `.claude-plugin/`, `agents/`, `autoplan/`, `captain/`, `capy/` implementing slash-command roles (`/office-hours`, `/review`, `/qa`, `/gstack-ship`).
- **Dual-Engine Browser Verification (`ARCHITECTURE.md`, `browse/`, `browser-skills/`):** Prefers the user's local Aside browser on macOS 15+ and falls back to a persistent headless Chromium daemon behind a compiled CLI (`$B`), keeping skill contracts identical across engines.
- **Safety & Supply Chain Guards:** `careful/` (destructive-command guard), `canary/`, `.osv-scanner.toml`, `SECURITY.md`.
- **Empirical Evaluation:** `benchmark/`, `benchmark-models/` — evaluates skills against plain model baselines and removes skills that do not beat the baseline.

## Architectural Takeaways for Open Incursion

1. **Multi-Model / Second-Reviewer Verification:** Combining an initial review with an independent second-model reviewer or deterministic panel improves defect detection over single-pass self-review.
2. **Destructive-Command Guardrails:** Intercepting destructive operations before execution aligns with Open Incursion's controlled patch proposal and human-approval gates.
3. **Evidence-Carrying Outputs:** Verification results must attach concrete command/test evidence rather than unverified assertions.

## Clean-Room & License Boundary

- **MIT License** is permissive and compatible with `open-incursion-private`'s MIT license, subject to preserving copyright/permission notices if code were reused.
- Per project policy, **zero third-party code was copied**; only architectural patterns were studied.
