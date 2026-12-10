---
id: ui-ux-engineering
name: ui-ux-engineering
version: 2.3.0
category: design
description: Professional product design, UX reasoning, pre-build spatial floorplans, symmetric 12-column alignment, anti-slop governance, cross-stack handoff, and 10-dimension visual QA.
precedence: 9
maturity: L5_VERIFIED
---

# UI/UX Engineering Skill (`ui-ux-engineering`)

**Version:** `2.2.0` | **Category:** `design` | **Precedence:** `9` | **Maturity:** `L5_VERIFIED`  
**Package Standard:** `npm` only (`npm install`, `npm run build`, never `pnpm`)

This skill establishes Open Incursion's unified design, spatial floorplan, and alignment standard. Both `skills/ui-ux-engineering/SKILL.md` and `framework/skills/ui-ux-engineering/SKILL.md` stay strictly synchronized so agents never operate on drifted UI rules.

---

## 1. Mandatory Pre-Build Gate: Spatial Floorplan Blueprint (Before Any UI Code)

Never generate JSX/TSX, HTML, or CSS directly from prose. Every screen must first emit a **Spatial Floorplan** (`WireframeEngine.generate_spatial_floorplan()` / `UIUXEngineeringEngine.generate_layout_floorplan()`) specifying:

1. **12-Column Track Assignment:** Every section (`Header`, `Hero`, `Primary Grid`, `Workflow Band`, `Footer`) declares its explicit column span (`1 / 13`, `3 / 13`, etc.) and `z-index` layer.
2. **Edge-to-Edge Full-Width Canvas:** Root wrappers use `w-full` with **symmetric inline gutters** (`padding-inline: clamp(16px, 3vw, 48px)`, or Tailwind `px-4 sm:px-6 lg:px-12`). Narrow boxed desktop wrappers (`mx-auto max-w-5xl` or smaller) that create dead empty left/right screen gaps are forbidden unless rendering an intentional auth/modal card.
3. **3-Tier Breakpoint Stack Matrix:**
   - **Mobile (`390px`):** 4 columns, `16px` gutter, vertical single-column stack, drawer/sheet nav.
   - **Tablet (`768px`):** 8 columns, `20px` gutter, 2-column modular grid, collapsible rail/top bar.
   - **Desktop (`1440px+`):** 12 columns, `24px` gutter, full-bleed symmetric layout, persistent nav.
4. **ASCII Spatial Floorplan Output:** Print the ASCII block diagram showing vertical flow, rail widths, and equal-edge column alignment before coding.

```text
+------------------------------------------------------------------+
| TopBar (w-full, col 1..13, h=72px, symmetric px-4..12)           |
+------------------------------------------------------------------+
| Hero (w-full, col 1..13, statement + interactive/3D stage)       |
+------------------------------------------------------------------+
| Sidebar (col 1..3, 240px) | Main Content Grid (col 4..13, gap-6) |
+------------------------------------------------------------------+
| Footer (w-full, col 1..13, balanced multi-column links)          |
+------------------------------------------------------------------+
```

---

## 2. Spatial Alignment & Structural Spacing Laws

To eliminate misaligned grids, uneven left/right edges, and floating elements:

1. **Symmetric Left/Right Gutters:** Left and right horizontal padding must match (`pl-N` == `pr-N` or `px-N`). Unbalanced offsets (`pl-8 pr-2`) are flagged by `audit_anti_slop()`.
2. **Uniform 4px / 8px Spacing Scale & Explicit Grid Gaps:** Every `grid` or `flex` multi-item track must explicitly declare `gap-*` (`gap-4`, `gap-6`, `gap-8`).
3. **Baseline & Optical Center Alignment:** Mixed-size headlines, KPI figures (`tabular-nums`), and badges inside cards must align along a shared vertical axis or `items-baseline` track.
4. **Minimum Interactive Touch Targets:** Buttons, links, tabs, and inputs enforce at least `44x44px` hit areas with `>= 8px` adjacent spacing.
5. **Scroll Choreography & 3D Motion:** Animate only compositor-safe properties (`transform`, `opacity`, `clip-path`). Always provide `prefers-reduced-motion: reduce` fallbacks and scroll-linked depth timelines without layout thrash.

---

## 3. Core Visual & Token Standards (Anti-AI-Slop)

| Anti-Slop / Generic Defect | Mandatory Premium Engineering Replacement |
| :--- | :--- |
| Dead left/right boxed screen gaps (`max-w-5xl mx-auto`) | Full-width `w-full` section containers with symmetric `padding-inline` |
| Mindless 4-card KPI grid monotony (`Total Users`, etc.) | Archetype-driven asymmetrical or prioritized task hierarchy |
| Purple gradient blur blobs (`from-purple-600 blur-3xl`) | Intentional archetype palette tokens (`--bg-void`, accent highlights) |
| Low-contrast cloudy glassmorphism (`bg-white/5 blur`) | High-contrast surfaces (`>= 4.5:1` text contrast) with subtle hairline borders |
| Unaligned flex/grid cards missing `gap-*` | Strict 12-column CSS Grid / subgrid tracks with explicit `gap-6` |
| Missing empty/loading/error/offline UI states | Explicit state coverage (`INITIAL`, `LOADING`, `EMPTY`, `ERROR`, `SUCCESS`) |

---

## 4. Eight Internal Capability Modules

1. **Module 1 — Product & UX Reasoning:** Identify `DesignArchetype` (`FINANCIAL_DASHBOARD`, `AI_DEVELOPER_TOOL`, `SAAS_ADMIN_APP`, `COMMAND_CENTER`, `WORKSPACE_INTERFACE`) and core task flows.
2. **Module 2 — Pre-Build Spatial Floorplan:** Produce zone column spans, ASCII blueprint, and `390px / 768px / 1440px` breakdown before generating UI files.
3. **Module 3 — Semantic Token Differentiation:** Generate non-generic typography (`clamp()` display/body scale), color, radius, and density tokens tailored to the archetype.
4. **Module 4 — Spatial Alignment & Anti-Slop Audit:** Run `UIUXEngineeringEngine.audit_anti_slop()` checking purple blur blobs, dead left/right side gaps, asymmetric `pl`/`pr`, and missing `gap-*`.
5. **Module 5 — Component & State Completeness:** Guarantee keyboard focus rings (`WCAG 2.2 AA`), ARIA landmarks, form validation states, and skeleton/empty recovery views.
6. **Module 6 — 3D & Scroll-Driven Motion Graphics:** Smooth GPU-composited scroll progress, sticky depth stages, and reduced-motion graceful degradation.
7. **Module 7 — 10-Dimension Visual QA Scorecard:** Score UX Clarity, Information Architecture, Visual Hierarchy, Typography, Layout & Spacing, Token Consistency, Responsiveness, Accessibility, Interaction States, and Product Fit (target `>= 85/100` `PASS`).
8. **Module 8 — Full-Stack Handoff Integration:** Coordinate cleanly into engineering implementation stages below.

---

## 5. End-to-End Stack Workflow Handoff

UI/UX connects directly into Open Incursion's step-by-step full-stack pipeline:

1. **Stage 1 — UI/UX Floorplan & Visual Contract (`ui-ux-engineering`):** Define archetype tokens, pre-build spatial floorplan, symmetric edge grid, and interactive state contracts.
2. **Stage 2 — Frontend Build ([frontend-engineering](../frontend-engineering/SKILL.md)):** Implement components using `npm`, aligned 12-column grids, typed API clients, and zero build/lint errors.
3. **Stage 3 — Backend & APIs ([backend-engineering](../backend-engineering/SKILL.md)):** Expose typed contracts (`OpenAPI`/`Zod`), server authorization, rate limiting, and structured RFC 7807 errors.
4. **Stage 4 — Database Schema ([database-engineering](../database-engineering/SKILL.md)):** Persist normalized entities, Expand-and-Contract zero-downtime migrations, indexes, RLS, and `pgvector` embeddings if AI-enabled.
5. **Stage 5 — AI Intelligence ([ai-engineering](../ai-engineering/SKILL.md)):** Ground retrieval/inference in Context7 + vector schemas, structured outputs, secret redaction, and deterministic evaluation gates.


---

## 6. Tier-1 Semantic Craft, Specular Hairlines & Tactile Physics

1. **Layered Surface Elevation:** Use a 4-step neutral semantic hierarchy (`var(--bg-primary)` canvas -> `var(--bg-surface)` surface -> `var(--bg-elevated)` elevated -> `var(--bg-hover)` interactive hover) with `1px solid var(--border-subtle)` hairline borders.
2. **Specular Top-Edge Highlights (Zero Blur):** Replace generic `backdrop-filter` glassmorphism with physical top-edge specular highlights (`box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.06)`).
3. **Tactile Spring Physics:** Use `--ease-spring: cubic-bezier(0.16, 1, 0.3, 1)` (`150ms` snap, `250ms` smooth) with `1px` lift on hover and `scale(0.985)` press feedback.
4. **Precision Typography & `kbd` Affordances:** Display headings use `-0.035em` tracking; numeric KPIs and tables enforce `font-variant-numeric: tabular-nums`; keyboard shortcuts (`⌘K`, `Esc`) are styled as crisp `kbd` keycaps.
5. **Interactive Product Surfaces & Shimmer Skeletons:** Landing pages and dashboards must show real, interactive product surfaces (command palettes, live state switchers, SVG DAGs) and `ui-skeleton` shimmer placeholders — never flat static placeholder boxes.
6. **User-Choice Coloring & Theme Freedom:** Never lock a project into a single forced color scheme. Always respect the user's chosen palette (e.g., Light Editorial, Dark Obsidian, Minimal Swiss, High-Contrast, or custom brand tokens) via semantic CSS custom properties (`data-theme`), while strictly enforcing `>= 4.5:1` WCAG contrast, hairline borders, and zero AI-slop.
7. **Full-Viewport Hero & Zero Dead Right-Edge Whitespace:** `html, body` MUST enforce `width: 100%; overflow-x: clip;` with symmetric gutters (`padding-inline: var(--gutter)`). Landing-page hero sections MUST fill the initial viewport (`min-height: calc(100dvh - var(--nav-h)); display: flex; align-items: center;`) so the next section appears **only after scrolling**—never peeking into the first screen or leaving dead whitespace on the right edge.
8. **Theme-Aware Text & Code/Terminal Surfaces (Text Awareness Check):** Never hardcode hex `background` or `color` on `<pre>`, `<code>`, or `.terminal` elements in HTML/CSS while pairing them with theme-relative text colors. Always bind both background and foreground to paired semantic tokens (`--terminal-bg` / `--terminal-text`) validated at `>= 4.5:1` contrast in every theme (`obsidian`, `editorial-light`, `swiss-minimal`).

## 7. Changelog
- `2.3.0`: Unified section numbering, replaced hardcoded hex examples with semantic tokens, standardized `--gutter` and `--nav-h`.
