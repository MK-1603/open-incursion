# OpenClone Module Ownership Map

| Subsystem | Primary Directory / Module | Responsibility |
|---|---|---|
| CLI & Dispatch | `src/openclone/cli.py` | Unified command routing (`openclone`, `aisdf`) |
| Terminal & Screen | `src/openclone/terminal/` | `OpenCloneShell`, `BannerRenderer`, `TerminalManager`, `CommandRegistry` |
| Lifecycle & Doctor | `src/openclone/lifecycle_checks.py` | `StartupManager`, `InitializationManager`, `DiagnosticManager` (14 categories) |
| Accounts & Browsers | `src/openclone/accounts/` | `GitHubAuthenticationManager`, `ChatGPTAuthManager`, `OpenAIProvider`, `BrowserManager`, `ApplicationRegistry` |
| Engineering & MK | `src/openclone/engineering/` | 20 departments, `MKFrameworkBridge`, dependency resolution |
| Intelligence & Prompts | `src/openclone/intelligence/` | `IntelligenceHub`, `PromptEngine`, `IntegrationHealthService` |
| Packaging & Setup | `packaging/windows/`, `setup.ps1` | PyInstaller spec, Inno Setup script, `build.ps1`, Portable ZIP |
| Verification & Audit | `src/openclone/core/`, `AUDIT/` | `CapabilityVerificationEngine`, `ModernizationValidator`, preservation audits |
