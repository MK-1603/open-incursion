# OpenClone Centralized UI Intelligence System

The **UI Intelligence System** (`openclone.uiux.ecosystem`) unifies discovery, verification, visual auditing, interactive preview/comparison, design-system adaptation, and approval-gated integration of external UI component ecosystems without duplicating OpenClone's existing UI/UX or governance engines.

```mermaid
flowchart TD
    Agents["Architect / UIUX / Frontend / QA / Orchestrator"] --> Facade["UIIntelligenceSystem"]
    Facade --> Registry["UILibraryRegistry (Verified Interfaces)"]
    Facade --> Discovery["UIDiscoveryEngine (Search & Filters)"]
    Facade --> Analyzer["UIAnalysisEngine (Reuses Hallmark / Impeccable / AntiPattern)"]
    Facade --> Preview["UIPreviewEngine (Sanitized Previews & Matrix)"]
    Facade --> Integrator["UIIntegrationEngine (Approval Digest & Token Adaptation)"]
```

---

## 1. Integrated External UI Ecosystems

Every registered ecosystem records explicitly verified interface flags (`UIVerifiedInterfaces`) so agents never assume an unverified API or MCP endpoint exists:

| Library ID | Source | Verified Integration Channels | Frameworks & Styling | License Model |
| :--- | :--- | :--- | :--- | :--- |
| `uilora` | `https://www.uilora.com/` | Official MCP, CLI (`npx uilora@latest add`), Direct Source | React, Next.js, React Native / Tailwind, TS | Freemium OSS (attribution req.) + Pro Tier |
| `forgeui-com` | `https://www.forgeui.com/` | Direct Source Copy-Paste *(no verified API or MCP)* | React, Next.js / Tailwind, shadcn/ui | Free Open Snippets + Paid Per-Template |
| `uiverse` | `https://uiverse.io/` | Community MCP (`uiverse-mcp`), Direct Source (`uiverse-io/galaxy`) | HTML, CSS, React, Next.js, Vue / Tailwind | MIT License (zero-JS CSS options) |
| `forgeui-org` | `https://www.forgeui.org/` | Official HTTP MCP (`forgeui.org/api/mcp`), NPM (`@forge-ui-official/core`), Shadcn Registry | React, Next.js / Tailwind v4, shadcn/ui | MIT License |

---

## 2. Core Components & Reuse Architecture

- **Registry** ([library_registry.py](../../src/openclone/uiux/ecosystem/library_registry.py)): Enforces `supports_method_verified()` before any MCP, CLI, API, or package workflow is selected.
- **Discovery** ([discovery.py](../../src/openclone/uiux/ecosystem/discovery.py)): Searches components, website sections, templates, admin blocks, and CSS/Framer animations by keyword, category, framework, styling, and commercial license clearance.
- **Analysis** ([analyzer.py](../../src/openclone/uiux/ecosystem/analyzer.py)): Directly reuses `HallmarkFrontendEngine`, `ImpeccableAuditor`, `AntiPatternScanner`, and `UIUXQualityAuditor`, adding compatibility scoring, responsive checks, accessibility heuristics, bundle/dependency auditing, license clearance, and static security scanning (blocking `eval`, `Function`, raw DOM sinks, remote shell piping, and hardcoded secrets).
- **Preview & Comparison** ([preview.py](../../src/openclone/uiux/ecosystem/preview.py)): Strips `<script>` and inline event handlers, pairs upstream URLs with OpenClone's 15 canonical UI states, and ranks multiple components side by side.
- **Approval-Gated Integration** ([integrator.py](../../src/openclone/uiux/ecosystem/integrator.py)): Converts HTML to JSX (`className`, `htmlFor`), snaps off-grid pixel spacing to 4px/8px increments, binds changes to a cryptographic SHA-256 `plan_digest`, rejects workspace escape (`..`), and verifies `package.json` lint/typecheck/build checks.

---

## 3. MCP Tools Exposed

`OpenCloneMCPServer` mounts six centralized tools:
1. `openclone_list_ui_libraries`
2. `openclone_discover_ui_components`
3. `openclone_analyze_ui_component`
4. `openclone_preview_or_compare_ui`
5. `openclone_prepare_ui_integration`
6. `openclone_assist_ui_agent`
