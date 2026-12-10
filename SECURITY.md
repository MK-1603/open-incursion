# Security Policy

## Scope and Architecture

Open Incursion follows a strict two-repository separation:

- **Public repository (`MK-1603/open-incursion`):** Contains public documentation, approved branding assets, governance files, and approved public releases.
- **Private development repository (`open-incursion-private`):** Contains internal development work, experimental implementations, and confidential engineering resources.

Publicly published files in this repository are open-source under the [Apache License 2.0](LICENSE) and may be cloned and reused under its terms. Confidential or proprietary components remain outside this public repository.

## Supported Versions

Open Incursion is currently in its **early repository foundation** stage (`< 0.1.0`). No production releases have been published yet.

| Version | Supported |
| :--- | :--- |
| `main` (foundation) | Security fixes and documentation updates only |

## Reporting a Vulnerability

If you discover a security vulnerability, exposed credential, or confidentiality issue:

1. **Do not** open a public GitHub issue with sensitive details, exploit steps, or leaked credentials.
2. **Report privately** using **GitHub Security Advisories** (`Security` → `Advisories` → `Report a vulnerability`) on [MK-1603/open-incursion](https://github.com/MK-1603/open-incursion/security/advisories).
3. Include:
   - Affected file, workflow, or component
   - Clear description of the issue and potential impact
   - Steps to reproduce (if applicable)

The sole maintainer (`Sai Krishnan S / MK-1603`) reviews all security reports and coordinates remediation.

## Credential and Secret Hygiene

- Never commit API keys, tokens, `.env` files, private keys (`*.pem`, `*.key`), or credentials.
- `.gitignore` prevents untracked local files from being staged, but it does **not** protect files already committed to Git history.
- If a credential is ever exposed, rotate and revoke it immediately before remediation.
