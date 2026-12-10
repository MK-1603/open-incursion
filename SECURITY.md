# Security Policy

## 1. Scope and Architecture

Open Incursion is maintained in a single public GitHub repository:

- **Repository:** [MK-1603/open-incursion](https://github.com/MK-1603/open-incursion)

The repository uses two primary branches:

| Branch | Purpose | Visibility |
| :--- | :--- | :--- |
| `main` | Production and approved public content | Public |
| `temp` | Development and testing | Public |

Both branches belong to the same public repository. Branch separation provides development workflow organization, **not** confidentiality.

Open Incursion's public repository contains approved project documentation, branding assets, governance files, engineering resources, and publicly released materials. All publicly published files are distributed under the [Apache License 2.0](LICENSE), subject to its terms.

Never commit secrets, credentials, confidential personal information, or materials that are not approved for public release.

---

## 2. Security Principles

Open Incursion follows these principles:

- Security must be considered throughout development.
- Public repository content must be suitable for public access.
- Credentials must never be stored in source control.
- Access must follow the principle of least privilege.
- Automated workflows must use restricted permissions.
- Dependencies must be monitored for known vulnerabilities.
- Security-sensitive changes must receive additional review.
- Discovered vulnerabilities must be handled responsibly.

---

## 3. Supported Versions

Open Incursion is currently at version `0.1.0` (pre-release / active development). No production software releases have been published yet.

| Version | Supported |
| :--- | :--- |
| `main` (foundation) | Security fixes and documentation updates |
| `temp` (development) | Security corrections and development validation |

Support status will be updated as official releases become available.

---

## 4. Repository and Branch Security

The repository uses `main` and `temp` for different development responsibilities.

### Production Branch: `main`

- Protect the production branch.
- Prevent unauthorized direct pushes.
- Require pull requests for changes.
- Require applicable CI and security checks.
- Prevent force pushes and accidental deletion.
- Restrict sensitive configuration changes to maintainer approval.

### Development Branch: `temp`

- Use for development and testing.
- Run applicable automated validation.
- Do not bypass security checks.
- Never commit confidential information.

Both branches are publicly accessible. A separate local working directory or Git Worktree does not make a branch private.

---

## 5. Access Control

- Repository access must follow the principle of least privilege.
- Only authorized maintainers should have write or administrative access.
- Third-party integrations must receive only necessary permissions.
- GitHub Apps should use repository-specific access wherever possible.
- Credentials must be stored using appropriate secure secret-management facilities.
- Access permissions should be reviewed periodically.
- Unnecessary integrations and permissions should be removed.

---

## 6. Reporting a Vulnerability

If you discover a security vulnerability, exposed credential, or confidentiality issue:

1. **Do not** open a public GitHub issue containing sensitive details, exploit instructions, or leaked credentials.
2. **Report privately** using GitHub Security Advisories: [Report a vulnerability](https://github.com/MK-1603/open-incursion/security/advisories).
3. Include:
   - Affected file, workflow, or component.
   - Clear description of the vulnerability.
   - Potential impact.
   - Steps to reproduce, where applicable.
   - Relevant supporting evidence.
4. Do not publicly disclose the vulnerability before coordinating with the maintainer.

The sole maintainer (`Sai Krishnan S / MK-1603`) reviews security reports and coordinates remediation.

---

## 7. Vulnerability Severity and Response

Security reports are assessed according to:

- Potential impact.
- Exploitability.
- Affected components.
- Exposure of credentials or sensitive information.
- Availability of mitigation.

Issues may be prioritized as **Critical**, **High**, **Medium**, or **Low**. Response and remediation priorities will depend on severity, reproducibility, and available mitigation. The maintainer will communicate with the reporter when additional information is required.

---

## 8. Credential and Secret Hygiene

Never commit:

- API keys.
- Access tokens.
- Passwords.
- `.env` files containing credentials.
- Private keys (`*.pem`, `*.key`).
- Database credentials.
- Cloud credentials.
- Authentication cookies or session tokens.
- GitHub App private keys.
- Sensitive personal information.

Use GitHub Actions Secrets or an appropriate secure secret-management service for automation credentials.

The `.gitignore` file prevents selected untracked files from being staged automatically. It does **not** protect files already committed to Git history.

If a credential is exposed:

1. Revoke or rotate the credential immediately.
2. Identify affected services and integrations.
3. Review relevant Git history and workflow logs.
4. Determine whether unauthorized access occurred.
5. Remove exposed material from active repository content.
6. Coordinate history cleanup where necessary.
7. Verify the credential can no longer be used.
8. Document the incident and corrective actions.

Removing a credential from the latest commit does **not** invalidate an already exposed credential.

---

## 9. GitHub Actions and CI/CD Security

All automated workflows must follow secure implementation practices:

- Use minimum required workflow permissions.
- Prefer read-only permissions by default.
- Grant write permissions only to jobs that require them.
- Pin third-party GitHub Actions to verified full commit SHAs.
- Avoid exposing secrets to untrusted pull-request code.
- Never print credentials or authentication tokens in workflow logs.
- Validate data before passing it into shell commands.
- Restrict deployment and publication credentials.
- Use concurrency controls where appropriate.
- Ensure failed security checks block eligible production changes.
- Security-sensitive workflow modifications require maintainer approval.

---

## 10. Dependency Security

Dependencies and third-party packages must be reviewed for known vulnerabilities. Where applicable:

- Enable Dependabot alerts.
- Enable dependency graph monitoring.
- Review security advisories.
- Update vulnerable dependencies.
- Review package sources and maintainers.
- Avoid unnecessary dependencies.
- Verify updates through applicable automated checks.
- Dependency updates must not bypass required validation.

---

## 11. Third-Party Integrations

External services and integrations must be evaluated before use (for example: GitHub Apps, CI/CD services, cloud providers, external APIs, package registries, and development automation tools).

- Integrations must use restricted credentials and minimum necessary permissions.
- Never embed integration credentials in source files or public documentation.

---

## 12. Data Protection and Public Publication

All content committed to this public repository must be appropriate for public distribution. Before publication, review changes for:

- Credentials and authentication secrets.
- Private personal information.
- Confidential implementation details.
- Sensitive configuration.
- Internal-only documentation.
- Unapproved third-party materials.

Publication checks must fail when sensitive content is detected. The development branch (`temp`) is public and must follow the same confidentiality requirements as `main`.

---

## 13. Security Verification

Security validation should include applicable checks such as:

- Secret scanning.
- Dependency vulnerability checks.
- Static analysis.
- Workflow configuration validation.
- File and content inspection.
- Permission reviews.
- Publication checks.

Security validation must be integrated into the development and production workflows as appropriate.

---

## 14. Responsible Disclosure

Security researchers are encouraged to report vulnerabilities privately. Please:

- Avoid accessing or modifying other people's data.
- Avoid disrupting services.
- Do not publicly expose credentials.
- Do not publish exploit details before coordinated disclosure.
- Provide sufficient information to reproduce and assess the issue.

The maintainer will coordinate remediation and disclosure where appropriate.

---

## 15. Security Policy Maintenance

This policy may be updated as Open Incursion evolves. Changes to security policies, repository permissions, publication rules, and authentication practices require maintainer review.

- **Project:** Open Incursion
- **Repository:** [MK-1603/open-incursion](https://github.com/MK-1603/open-incursion)
- **Security Reporting:** [GitHub Security Advisories](https://github.com/MK-1603/open-incursion/security/advisories)
- **Maintainer:** Sai Krishnan S (MK-1603)
- **License:** [Apache License 2.0](LICENSE)
