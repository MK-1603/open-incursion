# External Reference Analysis: `joshsegatt/SeniorOS`

## Repository Metadata

| Field | Value |
|---|---|
| Repository | `joshsegatt/SeniorOS` |
| URL | https://github.com/joshsegatt/SeniorOS |
| Default Branch | `main` |
| License | Apache License 2.0 |
| Archived | `false` |
| Stars / Forks | 3 / 0 (observed 2026-12-10) |
| Created / Last Pushed | 2026-10-25 / 2026-12-07 |
| Maintenance Status | Active (pushed 2026-12-07; CI workflow in `.github/workflows/ci.yml`) |

## Purpose & Architecture

`joshsegatt/SeniorOS` is a multi-agent plugin and skills pack (supporting Claude Code, Codex, Cursor, OpenCode, Antigravity, Grok CLI) focused on root-cause bug fixing, history safety, and proof-of-work verification.

Observed structural components:
- **Two-Plane Architecture (`ARCHITECTURE.md`):**
  1. **Reasoning Plane:** Model-facing skills and workflow guidance (`router`, `debug`, `review`, `finish`, `authoring`) for context, tradeoffs, and explanation.
  2. **Deterministic Plane:** Node.js `>=20` / TypeScript CLI and runtime (`src/`, `tests/`, `package.json`, `tsconfig.json`) for repeatable mechanics so models do not rediscover them every session.
- **Cross-IDE Packaging:** `.agents/`, `.claude-plugin/`, `.codex-plugin/`, `.cursor-plugin/`, `adapters/`, `hooks/`, `rules/`, `plugins/`.
- **Verification & Benchmarks:** `evals/` benchmarking root-cause resolution across multiple models (Claude Fable/Opus/Sonnet, GPT, Grok, Gemini) and enforcing that agents cannot declare completion until checks pass.

## Architectural Takeaways for Open Incursion

1. **Reasoning Plane vs. Deterministic Plane Separation:** Matches Open Incursion's architecture where `AiProviderRouter` / AI-assisted review provides reasoning while `SecurityReviewEngine`, `RbacDebugger`, `MasterDebugger`, and `RegressionVerificationEngine` enforce deterministic checks.
2. **Root-Cause Enforcement:** Debugging workflows must trace defects to their upstream root cause (even across modules) rather than patching symptoms.
3. **Completion Gate:** An agent/debugger cannot mark a fix verified until regression tests pass after the final edit.

## Clean-Room & License Boundary

- **Apache License 2.0** is a permissive license with an explicit patent grant and `NOTICE`/attribution requirements. Compatible with MIT for clean-room reference; **zero third-party code was copied** into `open-incursion-private`.
