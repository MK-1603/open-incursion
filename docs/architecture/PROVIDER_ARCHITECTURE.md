# Provider Architecture — OpenClone 1.0.0

OpenClone decouples engineering workflows from any single AI or hosting vendor via `src/openclone/accounts/`:

- **UnifiedProviderRegistry & UnifiedProviderRouter:** Tracks provider installation, configuration, and connection states (`NOT_CONFIGURED`, `AUTHENTICATING`, `CONNECTED`, `NOT_INSTALLED`).
- **Supported Integrations:** `OpenAI API`, `ChatGPT`, `Claude`, `GitHub`, and `Vercel`.
- **Credential Security:** Secrets are stored via Windows DPAPI (`windows-dpapi`) or environment variables and redacted from logs and reports.
- **Optionality:** All providers are optional; `openclone` runs offline and in local control-plane mode without API keys.
