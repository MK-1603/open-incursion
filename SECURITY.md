# Security Policy

## Scope and Visibility

Open Incursion uses a single public repository (`MK-1603/open-incursion`) with two branches:

- **`main`:** Public production branch.
- **`temp`:** Public development and testing branch.

Because the entire repository is public, **both `main` and `temp` are publicly visible**. Never commit API keys, passwords, private credentials, personal secrets, or confidential internal resources to either branch.

Published files in this repository are open-source under the [Apache License 2.0](LICENSE) and may be cloned and reused under its terms.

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
