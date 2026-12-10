<div align="center">

<img src="assets/branding/logo/open-incursion-logo-transparent.png" alt="Open Incursion Logo" width="520" />

# Open Incursion

**One Core. Every Engineering Workflow.**

*An open-source software engineering framework designed to help developers engineer, build, automate, validate, and refine software-based systems across technologies, platforms, and engineering domains.*

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache_2.0-blue.svg" alt="License: Apache 2.0" height="22" /></a>
  <a href="#project-status"><img src="https://img.shields.io/badge/Status-Early_Foundation-orange.svg" alt="Status: Early Foundation" height="22" /></a>
  <a href="#maintenance-and-governance"><img src="https://img.shields.io/badge/Governance-Sole_Maintainer-lightgrey.svg" alt="Governance: Sole Maintainer" height="22" /></a>
</p>

</div>

---

## Table of Contents

- [Introduction](#introduction)
- [Why Open Incursion?](#why-open-incursion)
- [Vision and Mission](#vision-and-mission)
- [What Can You Build?](#what-can-you-build)
- [How to Use Open Incursion](#how-to-use-open-incursion)
- [Development Environments](#development-environments)
- [Examples and Use Cases](#examples-and-use-cases)
- [Project Documentation](#project-documentation)
- [Project Status](#project-status)
- [Security and Privacy](#security-and-privacy)
- [Maintenance and Governance](#maintenance-and-governance)
- [License](#license)
- [Ownership](#ownership)
- [Closing Statement](#closing-statement)

---

## Introduction

**Open Incursion** is an open-source software engineering framework designed to help developers engineer, build, automate, validate, and refine software-based systems across different technologies, platforms, and engineering domains.

It aims to provide a structured and extensible engineering foundation for creating everything from applications and developer utilities to complex software platforms, automation systems, artificial intelligence solutions, machine learning models, frameworks, libraries, and software engines.

Open Incursion is **not** positioned as merely:

- An AI coding assistant
- A chatbot
- A code generator
- An application builder restricted to one platform
- A collection of prompts
- A single-purpose automation tool

Its broader purpose is to support the end-to-end engineering process behind creating and improving reliable software-based systems.

### Intended Audience

Open Incursion is designed for a broad developer audience, including:

- Software engineers and application developers
- AI, machine learning, and automation engineers
- Technical teams and solo builders

---

## Why Open Incursion?

Modern software development has access to more knowledge, tooling, and AI capability than ever before. Yet a persistent gap remains between **knowing how to write code** and **consistently engineering reliable software systems**.

When building non-trivial software, teams and solo developers frequently encounter:

- **Inconsistent execution:** Ad-hoc workflows that produce uneven results across tasks, modules, or contributors.
- **Incomplete implementations:** Solutions that handle the happy path but miss edge cases, error handling, or operational requirements.
- **Integration issues:** Components that work in isolation but fail when wired together across frontends, backends, data pipelines, or external services.
- **Insufficient validation:** Missing verification, weak testing discipline, and late discovery of regressions.

Structured engineering processes matter because reliability is rarely an accident. Open Incursion is motivated by the need to bridge the gap between capability and execution—bringing repeatable structure, architectural clarity, and systematic validation to every stage of software creation.

---

## Vision and Mission

- **Vision:** A unified, extensible open-source engineering foundation capable of supporting every software engineering workflow across stacks, platforms, and domains.
- **Mission:** Equip developers with structured, repeatable engineering workflows that turn concepts into well-architected, validated, and maintainable software systems.

### Core Philosophy

> **From an idea to an engineered system.**

---

## What Can You Build?

Open Incursion is being designed to support a broad spectrum of software engineering domains. The categories below represent the **intended application and engineering scope** of the framework—not currently implemented features:

| Category | Intended Domains |
| :--- | :--- |
| **Applications** | Web Applications, Mobile Applications, Desktop Applications, Command-Line Applications |
| **Platforms & Services** | Backend Systems, SaaS Platforms, Enterprise Applications |
| **Automation & Intelligence** | Automation Systems, AI Applications, Machine Learning Models |
| **Core & Tooling** | Software Engines, Frameworks and Libraries, Developer Tools |
| **Data & Infrastructure** | Data Engineering Systems, Infrastructure Software, Experimental Software |

---

## How to Use Open Incursion

Open Incursion provides a **browser-first engineering intelligence platform** (`Python 3.10+` standard library, zero external runtime dependencies).

### Quick Start (Local Platform & CLI)

```bash
# 1. Clone the repository
git clone https://github.com/MK-1603/open-incursion.git
cd open-incursion

# 2. Install in editable mode with development dependencies
pip install -e ".[dev]"

# 3. Verify the CLI installation (prints: Open Incursion 0.1.0)
open-incursion --version
open-incursion --help

# 4. Run the automated test suite
python -m pytest tests/ -v

# 5. Start the Open Incursion Web Platform (default: http://127.0.0.1:8787)
open-incursion
# Or explicitly with options:
open-incursion platform --host 127.0.0.1 --port 8787 --env development
```

### CLI Commands (Implemented vs. Planned)

- **Implemented (`0.1.0`):** `platform` (default when no subcommand is given), `version`, `status`, `doctor`, `agents`, `skills`, `workflows`, `mcp`, `security`, `debug`
- **Planned (return `not yet implemented`):** `init`, `architecture`, `develop`, `review`, `integrations`, `memory`, `projects`, `repositories`, `config`, `test`, `deploy`

### Core Platform Capabilities

- **CLI & Command Registry (`src/open_incursion/cli/`):** `open-incursion` entrypoint (`pyproject.toml`) with `CommandRegistry` routing implemented platform, inspection, security, and diagnostic commands.
- **Web Platform & REST/SSE API (`src/open_incursion/platform/server.py`):** Browser UI with live SSE monitoring (`/api/v1/events`), planning execution (`/api/v1/planning/execute`), independent review (`/api/v1/review/run`), security audits (`/api/v1/security/*`), and diagnostics (`/api/v1/debugger/*`).
- **Master Orchestrator (`src/open_incursion/engine/master.py`):** Coordinates `new_project`, `existing_project` (read-only audit), and `implementation_planning` modes.
- **Security & RBAC (`src/security/`):** 19 SaaS security controls and deny-by-default RBAC debugger (`12` attack/escalation scenarios).
- **Diagnostics (`src/debugger/`):** 15-component debugger, root cause analyzer, controlled patch proposals, and regression verification.
- **MCP & Memory (`src/open_incursion/mcp/`, `src/open_incursion/memory/`):** Truthful MCP connection tracking, read-only Core MCP resources, and versioned project memory.

---

## Development Environments

Open Incursion is intended to integrate across AI-assisted development tools, terminal environments, and major operating systems. Because the implementation is not yet published, **no environment is currently marked as supported or verified**.

### AI-Assisted Development Tools

| Environment | Status | Notes |
| :--- | :--- | :--- |
| Antigravity | Planned | Not verified |
| Claude Code | Planned | Not verified |
| ChatGPT | Planned | Not verified |
| Gemini | Planned | Not verified |

### Terminal & Operating Systems

| Category | Status | Notes |
| :--- | :--- | :--- |
| Python CLI (`open-incursion`) | Implemented (`0.1.0`) | Core platform, inspection, security, and debug commands active; workflow commands (`init`, `develop`, etc.) planned |
| Windows / macOS / Linux | Partial | Tested on Python 3.10+ locally; full cross-platform CI matrix planned |

---

## Examples and Use Cases

The scenarios below illustrate the **intended practical use cases** for Open Incursion once the framework is implemented. They are design targets rather than completed demonstrations:

- **Building a web application:** Structuring frontend, API, state management, and verification workflows for a modern web product.
- **Building a mobile application:** Coordinating cross-platform UI, navigation, device integration, and testing workflows.
- **Building a desktop application:** Managing native or cross-platform packaging, local persistence, and release validation.
- **Creating a CLI tool:** Designing argument parsing, command ergonomics, error handling, and automated CLI tests.
- **Developing an automation system:** Engineering reliable scheduled jobs, event-driven pipelines, and failure recovery.
- **Developing an AI/ML solution:** Organizing data preparation, model evaluation, inference integration, and guardrails.
- **Engineering a software engine:** Establishing modular core abstractions, performance benchmarks, and strict interface contracts.
- **Creating a framework or library:** Enforcing public API design, documentation standards, versioning, and regression suites.

---

## Project Documentation

Existing repository documentation:

- **Getting Started:** [Installation](docs/getting-started/installation.md) · [Quick Start](docs/getting-started/quickstart.md) · [First Project](docs/getting-started/first-project.md)
- **CLI & Platform:** [CLI Commands](docs/cli/commands.md) · [CLI Examples](docs/cli/examples.md) · [MCP Integration](docs/integrations/mcp.md)
- **Architecture:** [Overview](docs/architecture/overview.md) · [Core Engine](docs/architecture/core-engine.md) · [Integration Architecture](docs/architecture/integration-architecture.md) · [Architecture Reference](docs/ARCHITECTURE.md)
- **Development & Testing:** [Setup](docs/development/setup.md) · [Testing](docs/development/testing.md) · [Engineering Baseline](docs/reports/engineering-baseline.md) · [Identity Migration Report](docs/development/IDENTITY_MIGRATION_REPORT.md)
- **Security & Governance:** [Security Overview](docs/security/security-overview.md) · [Security Policy](SECURITY.md) · [Recovery Guide](docs/RECOVERY.md) · [Repository Structure](REPOSITORY_STRUCTURE.md) · [Documentation Governance](DOCUMENTATION_GOVERNANCE.md)
- **Licensing & Attribution:** [Apache License 2.0 (LICENSE)](LICENSE) · [Open-Source Attributions (NOTICE)](NOTICE)

---

## Project Status

Open Incursion is at version **`0.1.0`** (active pre-release development) and is **not yet published to PyPI**.

| Status | Items |
| :--- | :--- |
| **Available** | `open-incursion` CLI & `PlatformServer` (`src/open_incursion/`), 19-control Security Engine & RBAC Debugger (`src/security/`), 15-component Debugger (`src/debugger/`), curated `agents/`, `skills/`, `mcp/`, `memory/`, `core/`, automated pytest suite (`tests/`), and architecture/security/debugging documentation |
| **In Development** | Live external provider adapters, expanded UI workflows, and additional CLI subcommands (`init`, `architecture`, `develop`, `review`, `integrations`, `memory`, `projects`, `repositories`, `config`, `test`, `deploy`) |
| **Planned** | Packaged PyPI/container distribution and verified external IDE extensions |

---

## Security and Privacy

- **Responsible Security Reporting:** If you discover a security concern or potential vulnerability in this repository, please report it responsibly through [GitHub Issues](https://github.com/MK-1603/open-incursion/issues) without publicly disclosing sensitive details.
- **Avoiding Credential Exposure:** Never commit API keys, tokens, `.env` files, private certificates, or local credentials to the repository. Note that `.gitignore` only prevents untracked files from being staged; it does not protect files that have already been committed.
- **Configuration Hygiene:** Keep environment-specific secrets and local overrides outside version control.
- **Public vs. Private Boundary:** This public repository contains public documentation, branding assets, and public interfaces only. Internal or proprietary engineering resources remain outside this public repository.

---

## Maintenance and Governance

Open Incursion operates under a **sole-maintainer** governance model:

- The project is maintained by its original creator, **Sai Krishnan S (MK-1603)**.
- **External pull requests are not currently accepted.**
- The maintainer controls project direction, architecture, and releases.
- Bug reports, feedback, and suggestions may be submitted via [GitHub Issues](https://github.com/MK-1603/open-incursion/issues) for consideration.

---

## License

Open Incursion is licensed under the **Apache License, Version 2.0** (`Apache-2.0`).

- See [LICENSE](LICENSE) for the complete official license text.
- See [NOTICE](NOTICE) and the [Engineering Baseline](docs/reports/engineering-baseline.md) for open-source attributions and the integrated OpenClone engineering foundation.

---

## Ownership

- **Maintainer & Copyright Holder:** Sai Krishnan S (MK-1603)
- **GitHub:** [MK-1603](https://github.com/MK-1603)
- **Repository:** [https://github.com/MK-1603/open-incursion](https://github.com/MK-1603/open-incursion)

---

## Closing Statement

**One Core. Every Engineering Workflow.**

[https://github.com/MK-1603/open-incursion](https://github.com/MK-1603/open-incursion)
