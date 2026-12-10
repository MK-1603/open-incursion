# OpenClone Upgraded Architecture (Non-Destructive)

OpenClone unifies CLI, terminal, engineering intelligence, registries, accounts, and Windows distribution without removing or breaking any existing packages.

```
CLI Entrypoints (openclone, aisdf, OpenClone.exe)
  ├── Terminal & Screen (OpenCloneShell, BannerRenderer, TerminalManager)
  ├── Lifecycle & Diagnostics (StartupManager, DiagnosticManager, ModernizationValidator)
  ├── Centralized Registries (CommandRegistry, EngineeringRegistry, UnifiedProviderRegistry, ApplicationRegistry)
  ├── Engineering & Intelligence (MKFrameworkBridge, IntelligenceHub, PromptEngine, AgentRuntime, HarnessEngine)
  ├── Accounts & Browser (GitHubAuthenticationManager, ChatGPTAuthManager, OpenAIProvider, BrowserManager)
  └── Core Runtime & Security (runtime_paths, env, CredentialSecurityManager, CapabilityVerificationEngine)
```
