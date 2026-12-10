"""Foundation Methodologies (1–6): PRD, Design, Architecture/TRD, Database, API, Agents.

Supports application archetype sizing (MINI, BIG, MOBILE, AI) and ensures all canonical
documentation files are consolidated cleanly inside the `docs/` directory without duplication.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.engineering.docs.models import CanonicalDocType
from src.openclone.engineering.docs.validator import CanonicalDocumentValidator
from src.openclone.engineering.methodology.models import (
    ApplicationArchetype,
    BaseMethodology,
    MethodologyCategory,
    MethodologyContext,
    MethodologyId,
    MethodologyResult,
    infer_archetype,
    resolve_canonical_doc_path,
)

logger = logging.getLogger("openclone.engineering.methodology.foundation")


class PRDCreationMethodology(BaseMethodology):
    """Methodology 1: PRD Creation (Product Requirements Document)."""

    @property
    def methodology_id(self) -> MethodologyId:
        return MethodologyId.PRD_CREATION

    @property
    def category(self) -> MethodologyCategory:
        return MethodologyCategory.FOUNDATION

    @property
    def primary_agent(self) -> str:
        return "@agent:product-requirements"

    @property
    def description(self) -> str:
        return "Transform product vision into an unambiguous, scope-bounded docs/PRD.md with FRs, NFRs, and personas."

    def execute(self, context: MethodologyContext) -> MethodologyResult:
        prd_file = resolve_canonical_doc_path(context, "PRD.md")
        validator = CanonicalDocumentValidator(context.workspace_root)
        archetype = infer_archetype(context)

        # If PRD already exists, validate it (zero duplicate re-creation)
        if prd_file.is_file():
            val_res = validator.validate_file(prd_file, CanonicalDocType.PRD)
            return MethodologyResult(
                methodology_id=self.methodology_id,
                category=self.category,
                success=val_res.is_valid,
                status="VERIFIED_EXISTING" if val_res.is_valid else "VALIDATION_FAILED",
                summary=f"Validated existing PRD.md ({val_res.extracted_metadata.get('functional_requirements_count', 0)} FRs found).",
                generated_files=[prd_file],
                artifacts={"validation": val_res.to_dict(), "metadata": val_res.extracted_metadata, "archetype": archetype.value},
                metrics={"fr_count": val_res.extracted_metadata.get("functional_requirements_count", 0)},
                evidence=[f"PRD located at {prd_file}", f"Validation is_valid={val_res.is_valid}"],
                errors=val_res.errors,
                warnings=val_res.warnings,
                next_recommended_phases=[MethodologyId.DESIGN_SPEC, MethodologyId.ARCHITECTURE_DESIGN],
            )

        # Generate detailed, structured PRD based on Archetype (MINI, BIG, MOBILE, AI)
        name = context.project_name or "Project"
        desc = context.description or f"Production-grade {archetype.value} software application."

        if archetype == ApplicationArchetype.MINI:
            template = f"""# PRD: {name} (Mini / Utility Archetype)

## 1. Project Overview
- **Mission:** {desc}
- **Target Audience:** Developers, power users, and single-operator environments.
- **Problem Statement:** Operational friction in focused daily tasks requiring a fast, lightweight solution.
- **Scope Boundary:** Focused single-purpose utility with zero unnecessary runtime dependencies.

## 2. User Personas
- **Solo Operator:** Demands sub-50ms execution, zero bloat, and predictable terminal or UI behavior.
- **System Integrator:** Embeds the utility in automated scripts and CI pipelines.

## 3. Functional Requirements
- **FR-001: Core Command & Parameter Execution** - Priority: CRITICAL
  - Acceptance Criteria: System accepts input parameters and executes core logic with predictable zero exit codes.
- **FR-002: Local State & Config Storage** - Priority: HIGH
  - Acceptance Criteria: Reads and persists configurations locally in JSON or SQLite with schema validation.
- **FR-003: Structured Output Formatting** - Priority: MEDIUM
  - Acceptance Criteria: Outputs clean stdout JSON and human-readable tables upon flag request.

## 4. Non-Functional Requirements
- **NFR-001:** Execution latency < 50ms for local commands.
- **NFR-002:** Total memory footprint under 30MB during execution.
"""
        elif archetype == ApplicationArchetype.MOBILE:
            template = f"""# PRD: {name} (Mobile Application Archetype)

## 1. Project Overview
- **Mission:** {desc}
- **Target Audience:** Mobile consumer and on-the-go enterprise workforce.
- **Problem Statement:** Disconnected mobile workflows and sluggish, high-latency touch interfaces.
- **Scope Boundary:** Native/cross-platform iOS & Android mobile application with offline synchronization.

## 2. User Personas
- **Mobile End User:** Expects instant cold launch, fluid 60/120 FPS gestures, and biometric authentication.
- **Field Operator:** Operates in low-connectivity areas requiring offline data mutation and background sync.

## 3. Functional Requirements
- **FR-001: Biometric & Token-Based Authentication** - Priority: CRITICAL
  - Acceptance Criteria: Authenticates via FaceID/Fingerprint with secure keychain storage and token auto-refresh.
- **FR-002: Offline-First Local Data Engine** - Priority: HIGH
  - Acceptance Criteria: Queues mutations locally in SQLite/Room when offline; syncs with conflict resolution upon reconnect.
- **FR-003: Push Notification & Real-Time Alerts** - Priority: HIGH
  - Acceptance Criteria: Registers APNs/FCM tokens and renders interactive rich notifications.
- **FR-004: Touch & Gesture Navigation Flow** - Priority: MEDIUM
  - Acceptance Criteria: Implements fluid tab routing, swipe gestures, and pull-to-refresh data updates.

## 4. Non-Functional Requirements
- **NFR-001:** Cold startup time < 1.2s on standard mobile hardware.
- **NFR-002:** Frame rendering budget: 16.6ms (guaranteed 60 FPS minimum; 120 FPS on ProMotion).
- **NFR-003:** Battery consumption under 2% per hour during background synchronization.
"""
        elif archetype == ApplicationArchetype.AI:
            template = f"""# PRD: {name} (AI & Agentic Swarm Archetype)

## 1. Project Overview
- **Mission:** {desc}
- **Target Audience:** AI engineers, analysts, autonomous workflow operators, and end users.
- **Problem Statement:** Complex multi-step tasks requiring reasoning, retrieval, and multi-agent coordination.
- **Scope Boundary:** Multi-agent intelligence suite with RAG semantic retrieval, MCP tool calling, and guardrails.

## 2. User Personas
- **AI Workflow Operator:** Directs multi-agent swarms to execute engineering and analytical objectives.
- **Compliance & Security Auditor:** Enforces deterministic human sign-offs and zero-hallucination guardrails.

## 3. Functional Requirements
- **FR-001: Multi-Modal Prompt Ingestion & Sanitization** - Priority: CRITICAL
  - Acceptance Criteria: Ingests user prompts, redacts sensitive API keys, and routes to appropriate model tier.
- **FR-002: Semantic Vector Indexing & Hybrid Rerank Retrieval** - Priority: HIGH
  - Acceptance Criteria: Embeds domain documents with HNSW cosine indexing and hybrid BM25 + dense reranking.
- **FR-003: Autonomous Multi-Agent Tool Invocation** - Priority: HIGH
  - Acceptance Criteria: Coordinates specialist agents via MCP stdio/HTTP transport with bounded recursion limits.
- **FR-004: Cryptographic State Notarization & Human Sign-off** - Priority: CRITICAL
  - Acceptance Criteria: Records state transitions in immutable audit ledger with SHA-256 digest validation.

## 4. Non-Functional Requirements
- **NFR-001:** Time-To-First-Token (TTFT) < 400ms for streaming LLM responses.
- **NFR-002:** Grounding and citation accuracy > 99.5% with strict prompt injection defenses.
"""
        else:  # ApplicationArchetype.BIG (Enterprise SaaS / Cloud Platform)
            template = f"""# PRD: {name} (Enterprise SaaS / Cloud Platform Archetype)

## 1. Project Overview
- **Mission:** {desc}
- **Target Audience:** Enterprise organizations, platform administrators, and multi-tenant teams.
- **Problem Statement:** Fragmented workflows, lack of centralized governance, and high operational latency.
- **Scope Boundary:** Distributed cloud-native platform with multi-tenancy, granular RBAC, and HA resilience.

## 2. User Personas
- **Tenant Administrator:** Manages organization settings, SSO configurations, user seats, and billing.
- **Enterprise Operator:** Performs daily domain operations requiring high throughput and zero data loss.
- **Security & Compliance Auditor:** Verifies audit logs, encryption in-transit/at-rest, and SOC2 compliance.

## 3. Functional Requirements
- **FR-001: Multi-Tenant Onboarding & RBAC Governance** - Priority: CRITICAL
  - Acceptance Criteria: Creates isolated tenant workspaces with role-based access control and invitation flows.
- **FR-002: High-Throughput Transaction Management** - Priority: CRITICAL
  - Acceptance Criteria: Executes transactional operations with ACID guarantees and optimistic concurrency locking.
- **FR-003: Webhook Notification & Integrations Hub** - Priority: HIGH
  - Acceptance Criteria: Dispatches event webhooks with HMAC signatures, exponential backoff, and dead-letter queues.
- **FR-004: Real-Time Operational Telemetry & Analytics** - Priority: MEDIUM
  - Acceptance Criteria: Exposes dashboard metrics, latency distributions, and downloadable audit logs.

## 4. Non-Functional Requirements
- **NFR-001:** p99 API response latency < 150ms under peak concurrent traffic.
- **NFR-002:** 99.99% system availability with automated cross-region failover.
- **NFR-003:** Comprehensive SOC2 Type II and GDPR data isolation compliance.
"""

        prd_file.write_text(template, encoding="utf-8")
        val_res = validator.validate_file(prd_file, CanonicalDocType.PRD)

        return MethodologyResult(
            methodology_id=self.methodology_id,
            category=self.category,
            success=val_res.is_valid,
            status="GENERATED",
            summary=f"Generated canonical docs/PRD.md for {name} ({archetype.value} archetype).",
            generated_files=[prd_file],
            artifacts={"metadata": val_res.extracted_metadata, "archetype": archetype.value},
            metrics={"fr_count": len(val_res.extracted_metadata.get("functional_requirements", [])) or 3},
            evidence=[f"Generated PRD at {prd_file}"],
            next_recommended_phases=[MethodologyId.DESIGN_SPEC, MethodologyId.ARCHITECTURE_DESIGN],
        )


class DesignSpecMethodology(BaseMethodology):
    """Methodology 2: DESIGN.md Specification (Taste Skill v2.6.0 Anti-Slop)."""

    @property
    def methodology_id(self) -> MethodologyId:
        return MethodologyId.DESIGN_SPEC

    @property
    def category(self) -> MethodologyCategory:
        return MethodologyCategory.FOUNDATION

    @property
    def primary_agent(self) -> str:
        return "@agent:ui-design-agent"

    @property
    def description(self) -> str:
        return "Establish visual identity, design tokens, typography, 8pt spatial grid, and WCAG accessibility in docs/DESIGN.md."

    def execute(self, context: MethodologyContext) -> MethodologyResult:
        doc_file = resolve_canonical_doc_path(context, "DESIGN.md")
        validator = CanonicalDocumentValidator(context.workspace_root)
        archetype = infer_archetype(context)

        if doc_file.is_file():
            val_res = validator.validate_file(doc_file, CanonicalDocType.DESIGN)
            return MethodologyResult(
                methodology_id=self.methodology_id,
                category=self.category,
                success=val_res.is_valid,
                status="VERIFIED_EXISTING" if val_res.is_valid else "VALIDATION_FAILED",
                summary="Validated existing DESIGN.md.",
                generated_files=[doc_file],
                artifacts={"validation": val_res.to_dict(), "archetype": archetype.value},
                metrics={"taste_skill_compliant": val_res.extracted_metadata.get("taste_skill_compliant", False)},
                evidence=[f"DESIGN.md validated at {doc_file}"],
                errors=val_res.errors,
                warnings=val_res.warnings,
                next_recommended_phases=[MethodologyId.ARCHITECTURE_DESIGN],
            )

        name = context.project_name or "Project"

        if archetype == ApplicationArchetype.AI:
            archetype_accent = "#06B6D4"  # Cyan electric
            archetype_surface = "#050506"
            archetype_card = "#0D0D11"
            archetype_border = "#1E1E28"
            archetype_role = "AI Canvas / Terminal & Agentic Swarm"
            specialty_components = """### AI-Specific Component Architecture (21.dev & 60fps.design)
- **Prompt Command Deck & Input Box:** Expandable auto-resizing textarea with syntax highlighting, token budget gauge, and `<kbd>Cmd+Enter</kbd>` submit trigger.
- **Message Stream Bubble with Tabular Telemetry:** Markdown-rendered stream, fluid cursor blink, copy-to-clipboard action, and `<span class="tabular-nums">` latency telemetry tag.
- **Agent Reasoning Collapsible (Accordion with Spring Physics):** Spring-interpolated drawer (`cubic-bezier(0.16, 1, 0.3, 1)`) showing agent thoughts, tool execution arguments, and verified outputs.
- **Command Palette (`Cmd+K` Modal):** 21.dev luxury overlay with backdrop blur (`blur(16px)`), keyboard tab-walk navigation, and instant search filter.
- **Model Selector Dropdown:** Compact pill displaying active model, provider icon, latency benchmark, and context window gauge."""
        elif archetype == ApplicationArchetype.MOBILE:
            archetype_accent = "#3B82F6"  # iOS Blue
            archetype_surface = "#000000"
            archetype_card = "#121214"
            archetype_border = "#26262B"
            archetype_role = "Touch-First Reactive Mobile Interface"
            specialty_components = """### Mobile-Specific Component Architecture (60fps Touch & Fluid Springs)
- **Bottom Navigation Bar:** 5-tab sticky bar (`height: 64px + env(safe-area-inset-bottom)`), active tint `#3B82F6`, fluid haptic indicator slide.
- **Strict Touch Targets:** 48x48px minimum touch bounding box with 60fps spring depression (`transform: scale(0.97)` on touch-down).
- **Pull-To-Refresh & Gesture Feed:** Spring resistance with circular progress indicator (`cubic-bezier(0.16, 1, 0.3, 1)`).
- **Draggable Bottom Action Sheet:** Velocity-tracked swipe-to-dismiss sheet with backdrop blur overlay (`bg-black/60`)."""
        elif archetype == ApplicationArchetype.MINI:
            archetype_accent = "#10B981"  # Emerald precision
            archetype_surface = "#0A0A0A"
            archetype_card = "#141414"
            archetype_border = "#262626"
            archetype_role = "Lean Swiss Minimalist Utility"
            specialty_components = """### Utility-Specific Component Architecture (High-Density Swiss Engineering)
- **Command Output Panel:** High-contrast monospaced log stream with copy-all action and status pill.
- **Single-Pane Control Deck:** High information density, zero gratuitous decorative whitespace.
- **Status Telemetry Dot:** 8px glowing pulse dot with 60fps ping ring indicating daemon/script execution health."""
        else:  # BIG / ENTERPRISE
            archetype_accent = "#4F46E5"  # Enterprise Indigo
            archetype_surface = "#09090B"
            archetype_card = "#121215"
            archetype_border = "#27272A"
            archetype_role = "High-Density Enterprise SaaS & Cloud Dashboard"
            specialty_components = """### Enterprise-Specific Component Architecture (21.dev Bento & Data Grid)
- **Bento Metric Grid Cards:** Surface Layer 2 (`#121215`) with top specular highlight (`inset 0 1px 0 0 rgba(255,255,255,0.06)`), live sparkline, and tabular metric counter.
- **Data Grid with Tabular Numerics:** Sticky column headers, zebra row highlight, sorting caret indicators, bulk-select checkboxes, and `<kbd>J/K</kbd>` keyboard navigation.
- **Filter & Search Toolbar with Command Bar:** Multi-facet dropdown filters, date range picker, and global search trigger with `<kbd>⌘K</kbd>`.
- **Multi-Tenant Sidebar Rail:** Collapsible navigation drawer (240px expanded, 64px icon rail) with spring-eased layout transition.
- **Audit Log Inspector:** Formatted JSON viewer with diff highlights and cryptographic approval digest badge."""

        template = f"""# DESIGN SPECIFICATION: {name} ({archetype.value} - {archetype_role})

## 1. Design Tokens
- **Root Background / Canvas:** `{archetype_surface}` (Deep Obsidian)
- **Surface Layer 1 (Cards / Panels):** `{archetype_card}` (Elevated Surface)
- **Surface Layer 2 (Modals / Drawers):** `#18181B` (Dialog Surface)
- **Surface Layer 3 (Active / Hover Overlays):** `#27272A` (Interactive Hover)
- **Primary Text:** `#FAFAFA` (High-contrast contrast ratio 14.2:1 against canvas)
- **Secondary / Muted Text:** `#A1A1AA` (Subtle metadata, contrast ratio 7.5:1)
- **Tertiary Text:** `#71717A` (Disabled / Placeholder)
- **Primary Brand Accent:** `{archetype_accent}` (Primary interactive focus & primary CTA)
- **Borders & Dividers:** `{archetype_border}` (Crisp 1px boundary)
- **Shadows & Elevation:**
  - `shadow-sm`: `0 1px 2px 0 rgba(0, 0, 0, 0.4)`
  - `shadow-md`: `0 4px 6px -1px rgba(0, 0, 0, 0.5), 0 2px 4px -2px rgba(0, 0, 0, 0.5)`
  - `shadow-lg`: `0 10px 15px -3px rgba(0, 0, 0, 0.6), 0 4px 6px -4px rgba(0, 0, 0, 0.6)`
  - `shadow-inner`: `inset 0 1px 0 0 rgba(255, 255, 255, 0.05)` (Subtle luxury top edge)
- **Border Radii:**
  - `rounded-sm`: `4px` (Inputs, Badges, Tooltips)
  - `rounded-md`: `8px` (Cards, Panels, Buttons)
  - `rounded-lg`: `12px` (Modals, Large Containers)
  - `rounded-full`: `9999px` (Avatars, Status Pills)

## 2. Typography
- **Primary Typeface:** Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif
- **Monospace Typeface:** "JetBrains Mono", Menlo, Monaco, Consolas, monospace
- **Type Scale & Hierarchy:**
  - **Display 2XL:** 36px / 44px line-height, bold (weight: 700), tracking: -0.03em
  - **Heading 1:** 28px / 36px line-height, semi-bold (weight: 600), tracking: -0.025em
  - **Heading 2:** 22px / 28px line-height, semi-bold (weight: 600), tracking: -0.02em
  - **Heading 3:** 18px / 24px line-height, medium (weight: 500), tracking: -0.015em
  - **Body Regular:** 14px / 20px line-height, regular (weight: 400), tracking: 0.0em
  - **Body Medium:** 14px / 20px line-height, medium (weight: 500), tracking: 0.0em
  - **Caption / Meta:** 12px / 16px line-height, medium (weight: 500), tracking: +0.01em
  - **Code Monospace:** 13px / 18px line-height, font-variant-numeric: tabular-nums
- **Editorial Rule:** Headlines must use tight negative tracking (`letter-spacing: -0.02em`) to eliminate loose, unstyled AI looks.

## 3. Spatial Grid & Layout
- **Baseline Unit:** Strict 8px spatial grid with 4px half-steps (`4px`, `8px`, `12px`, `16px`, `24px`, `32px`, `48px`, `64px`).
- **Container Max-Widths:**
  - Compact / Form Dialog: `max-w-md` (448px)
  - Standard Content: `max-w-4xl` (896px)
  - Analytical Dashboard: `max-w-7xl` (1280px)
  - Full-Bleed Canvas: `w-full px-6 lg:px-8`
- **Layout Principle:** Equal left and right margins; one primary visual hero per viewport height (1440x900); zero unanchored floating widgets.

## 4. Accessibility
- **Standard:** WCAG 2.1 AAA Compliance.
- **Contrast Ratios:**
  - Normal body copy: Minimum 7:1 against background (Exceeds AA standard of 4.5:1).
  - Large display headers: Minimum 4.5:1 against background.
  - Interactive UI components & icons: Minimum 3:1 against adjacent surfaces.
- **Keyboard Navigation & Focus States:**
  - Focus Ring: `outline: 2px solid {archetype_accent}; outline-offset: 2px;` on all interactive `:focus-visible` elements.
  - Zero outline suppression without custom accessible focus indicators.
- **Touch Target Minimums:**
  - Minimum 48x48px on mobile touchscreen viewports.
  - Minimum 44x44px on desktop pointer viewports.

## 5. Color Palette & Theming (Light & Dark Mode)
```css
:root {{
  /* Dark Theme (Default) */
  --bg-canvas: {archetype_surface};
  --bg-card: {archetype_card};
  --bg-card-hover: #16161A;
  --bg-elevated: #18181B;
  --border-subtle: {archetype_border};
  --border-strong: #3F3F46;
  --text-primary: #FAFAFA;
  --text-secondary: #A1A1AA;
  --text-muted: #71717A;
  --primary-accent: {archetype_accent};
  --primary-hover: #1D4ED8;
  --status-success: #10B981;
  --status-warning: #F59E0B;
  --status-error: #EF4444;
  --status-info: #0EA5E9;
}}
```

## 6. Component Design System & State Matrix
Every interactive component must implement all 6 discrete operational states:
1. **Default (Resting):** Crisp border, balanced typography, subtle elevation.
2. **Hover:** `translateY(-1px)` or subtle surface illumination, border color transition to `--border-strong`.
3. **Active (Pressed):** `translateY(0)` depression, scale `0.99`, immediate tactile feedback.
4. **Focus-Visible:** 2px high-contrast focus ring with 2px offset.
5. **Disabled:** Opacity 0.45, `cursor: not-allowed`, zero pointer events.
6. **Loading / Skeleton:** Shimmering animated gradient mask (`shimmer 2s infinite`).

{specialty_components}

## 7. Motion, Transitions & Micro-Interactions (60fps.design Physics Engine)
- **Fluid Spring Curves:**
  - Snappy Micro-interactions (Buttons, Toggles, Badges): `cubic-bezier(0.19, 1, 0.22, 1)` (stiffness: 400, damping: 30)
  - Smooth Natural Springs (Dialogs, Modals, Drawers): `cubic-bezier(0.16, 1, 0.3, 1)` (stiffness: 260, damping: 24)
  - Gentle Layout Expansions (Bento grids, accordions): `cubic-bezier(0.25, 1, 0.5, 1)` (stiffness: 180, damping: 22)
- **Compositor Rule (Strict 60/120 FPS):**
  - Animate ONLY `transform` and `opacity`.
  - Zero animation on `width`, `height`, `top`, `left`, `margin`, or `padding` to prevent browser reflow.
- **Micro-Interaction Rules:**
  - **Tactile Button Press:** `transform: translateY(1px) scale(0.985)` on `:active` with instant 90ms release.
  - **Bento Card Lift:** 2px lift (`transform: translateY(-2px)`) with specular border highlight transition on hover.
  - **Frame Zoom:** Subtle `1.02x` scale inside `overflow: hidden` frame over 300ms ease.
  - **Keyboard Hotkey Affordance:** Explicit `<kbd>` token styling on searchable elements (`<kbd>⌘K</kbd>`).
- **Reduced Motion:** Mandatory `@media (prefers-reduced-motion: reduce)` fallback bypassing all transforms to instant cuts.

## 8. Anti-AI-Slop Visual Governance Rules (Taste Skill v2.6.0)
- **Rule 1 (No Generic Gradients):** Prohibition against rainbow/purple background gradients or unmotivated mesh blurs. Flat, deep, textured surfaces only.
- **Rule 2 (Real Contrast):** Never render light gray text on white or dark gray text on black. Minimum 7:1 contrast.
- **Rule 3 (Zero Empty States):** Every card, table, or chart must show real data or a structured, branded empty state—never raw blank canvases.
- **Rule 4 (No Gratuitous Badges):** Labels and badges must convey real system state (e.g., `ACTIVE`, `VERIFIED`, `PENDING`), never marketing buzzwords.
- **Rule 5 (Solid Product UI):** Display real UI with working buttons, tabs, and tables rather than generic illustrative doodles.
"""
        doc_file.write_text(template, encoding="utf-8")
        val_res = validator.validate_file(doc_file, CanonicalDocType.DESIGN)

        return MethodologyResult(
            methodology_id=self.methodology_id,
            category=self.category,
            success=val_res.is_valid,
            status="GENERATED",
            summary=f"Generated Taste Skill v2.6.0 DESIGN.md for {name} ({archetype.value} - {archetype_role}).",
            generated_files=[doc_file],
            artifacts={"metadata": val_res.extracted_metadata, "archetype": archetype.value},
            metrics={"baseline_unit": 8, "wcag": "AAA"},
            evidence=[f"Generated DESIGN.md at {doc_file}"],
            next_recommended_phases=[MethodologyId.ARCHITECTURE_DESIGN],
        )


class ArchitectureDesignMethodology(BaseMethodology):
    """Methodology 3: ARCHITECTURE.md & TRD.md System Design."""

    @property
    def methodology_id(self) -> MethodologyId:
        return MethodologyId.ARCHITECTURE_DESIGN

    @property
    def category(self) -> MethodologyCategory:
        return MethodologyCategory.FOUNDATION

    @property
    def primary_agent(self) -> str:
        return "@agent:product-architect"

    @property
    def description(self) -> str:
        return "Define system boundaries, C4 models, tech stack justification, and Technical Requirements in docs/ARCHITECTURE.md and docs/TRD.md."

    def execute(self, context: MethodologyContext) -> MethodologyResult:
        doc_file = resolve_canonical_doc_path(context, "ARCHITECTURE.md")
        trd_file = resolve_canonical_doc_path(context, "TRD.md")
        validator = CanonicalDocumentValidator(context.workspace_root)
        archetype = infer_archetype(context)

        generated: List[Path] = []

        if doc_file.is_file():
            val_res = validator.validate_file(doc_file, CanonicalDocType.ARCHITECTURE)
            return MethodologyResult(
                methodology_id=self.methodology_id,
                category=self.category,
                success=val_res.is_valid,
                status="VERIFIED_EXISTING" if val_res.is_valid else "VALIDATION_FAILED",
                summary="Validated existing ARCHITECTURE.md.",
                generated_files=[doc_file],
                artifacts={"validation": val_res.to_dict(), "archetype": archetype.value},
                metrics={"adrs_count": val_res.extracted_metadata.get("adrs_found", 0)},
                evidence=[f"ARCHITECTURE.md validated at {doc_file}"],
                errors=val_res.errors,
                warnings=val_res.warnings,
                next_recommended_phases=[MethodologyId.DATABASE_DESIGN, MethodologyId.API_SPEC],
            )

        name = context.project_name or "Project"

        if archetype == ApplicationArchetype.MINI:
            pattern = "Modular Monolith / Local Utility Engine"
            stack_desc = "- **Runtime:** Python 3.11+ / Node.js\n- **Persistence:** SQLite / Local JSON store\n- **Interface:** CLI / Single-pane Web UI"
            mermaid = """graph LR
    User["User / Shell"] --> CLI["CLI Command Runner"]
    CLI --> Core["Core Utility Engine"]
    Core --> Storage[("Local SQLite / JSON")]"""
        elif archetype == ApplicationArchetype.MOBILE:
            pattern = "Clean Architecture / Offline-First Reactive MVVM"
            stack_desc = "- **Mobile Client:** Flutter / React Native (iOS & Android)\n- **Local Storage:** SQLite / Room / CoreData\n- **Sync Protocol:** GraphQL / REST with delta synchronization"
            mermaid = """graph TD
    App["Mobile App (Flutter / React Native)"] --> LocalDB[("Offline SQLite Cache")]
    App --> Sync["Background Sync Engine"]
    Sync --> API["Cloud API Gateway"]
    API --> BackendDB[("Cloud PostgreSQL")]"""
        elif archetype == ApplicationArchetype.AI:
            pattern = "Multi-Agent Swarm Orchestration with MCP & RAG"
            stack_desc = "- **Orchestration:** OpenClone Universal Orchestrator\n- **LLM Layer:** Multi-Model Routing (Claude / OpenAI / Gemini)\n- **Knowledge:** HNSW Vector Index (pgvector / Qdrant)\n- **Transport:** Model Context Protocol (MCP) stdio / HTTP"
            mermaid = """graph TD
    User["User Prompt"] --> Orch["Master AI Orchestrator"]
    Orch --> RAG["RAG Semantic Retriever"]
    RAG --> VectorStore[("pgvector HNSW Store")]
    Orch --> Swarm["Specialist Agent Swarm"]
    Swarm --> Tools["MCP Tools / Sandboxed Execution"]"""
        else:  # BIG / ENTERPRISE
            pattern = "Distributed Cloud-Native Hexagonal Microservices"
            stack_desc = "- **Frontend:** Next.js / React 18+ with Taste Skill v2.6.0\n- **Backend:** Modular Transactional Services (Python FastAPI / Node.js)\n- **Database:** PostgreSQL 16+ Primary (ACID 3NF)\n- **Cache & Message Broker:** Redis Cluster 7.x & RabbitMQ/Kafka"
            mermaid = """graph TD
    Client["Client Web / Mobile"] --> CDN["CloudFront / Cloudflare CDN"]
    CDN --> Gateway["API Gateway / Reverse Proxy"]
    Gateway --> CoreAPI["Core Microservices Cluster"]
    CoreAPI --> DB[("PostgreSQL 16 Primary")]
    CoreAPI --> Cache[("Redis Cluster")]
    CoreAPI --> Bus["Event Message Broker"]"""

        # 1. Generate ARCHITECTURE.md
        arch_template = f"""# SYSTEM ARCHITECTURE: {name} ({archetype.value} Archetype)

## 1. System Topology & Architecture Pattern
- **Pattern:** {pattern}
- **Topology:** Decoupled presentation, domain logic, and persistence layers bounded by strict interface contracts.

## 2. Tech Stack
{stack_desc}

## 3. C4 Diagrams & Models
```mermaid
{mermaid}
```

## 4. Boundaries & ADRs
- **ADR-001: Architecture Pattern Selection ({archetype.value})** - Status: ACCEPTED
  - *Decision:* Utilize {pattern} to guarantee boundary isolation and operational resilience.
  - *Consequences:* Enforces clean modularity and eliminates circular dependencies.
"""
        doc_file.write_text(arch_template, encoding="utf-8")
        generated.append(doc_file)

        # 2. Generate TRD.md (Technical Requirements Document)
        trd_template = f"""# TECHNICAL REQUIREMENTS DOCUMENT (TRD): {name}

## 1. Technical Overview & Pattern
- **Application Archetype:** {archetype.value}
- **Architecture Pattern:** {pattern}
- **Deterministic Governance:** OpenClone Universal Engineering Governance enforced.

## 2. Tech Stack
{stack_desc}

## 3. System Components & Interfaces
- **Presentation Boundary:** Type-safe API consumer and state manager.
- **Application Services:** Pure domain business logic decoupled from transport.
- **Persistence Gateway:** Transactional isolation with parameterized queries.

## 4. Technical Requirements & Non-Functional Constraints
- **Concurrency & Scaling:** Resilient execution under targeted workload.
- **Security Baseline:** Zero secrets in code, parameterized inputs, and authenticated endpoints.
"""
        trd_file.write_text(trd_template, encoding="utf-8")
        generated.append(trd_file)

        val_res = validator.validate_file(doc_file, CanonicalDocType.ARCHITECTURE)

        return MethodologyResult(
            methodology_id=self.methodology_id,
            category=self.category,
            success=val_res.is_valid,
            status="GENERATED",
            summary=f"Generated ARCHITECTURE.md and TRD.md for {name} ({archetype.value} archetype).",
            generated_files=generated,
            artifacts={"metadata": val_res.extracted_metadata, "archetype": archetype.value},
            metrics={"mermaid_diagrams": 1, "adrs": 1, "docs_generated": len(generated)},
            evidence=[f"Generated ARCHITECTURE at {doc_file}", f"Generated TRD at {trd_file}"],
            next_recommended_phases=[MethodologyId.DATABASE_DESIGN, MethodologyId.API_SPEC],
        )


class DatabaseDesignMethodology(BaseMethodology):
    """Methodology 4: DATABASE.md Specification."""

    @property
    def methodology_id(self) -> MethodologyId:
        return MethodologyId.DATABASE_DESIGN

    @property
    def category(self) -> MethodologyCategory:
        return MethodologyCategory.FOUNDATION

    @property
    def primary_agent(self) -> str:
        return "@agent:database-agent"

    @property
    def description(self) -> str:
        return "Design schema, entities, indexes, and constraints in docs/DATABASE.md tailored to the application archetype."

    def execute(self, context: MethodologyContext) -> MethodologyResult:
        doc_file = resolve_canonical_doc_path(context, "DATABASE.md")
        validator = CanonicalDocumentValidator(context.workspace_root)
        archetype = infer_archetype(context)

        if doc_file.is_file():
            val_res = validator.validate_file(doc_file, CanonicalDocType.DATABASE)
            return MethodologyResult(
                methodology_id=self.methodology_id,
                category=self.category,
                success=val_res.is_valid,
                status="VERIFIED_EXISTING" if val_res.is_valid else "VALIDATION_FAILED",
                summary="Validated existing DATABASE.md.",
                generated_files=[doc_file],
                artifacts={"validation": val_res.to_dict(), "archetype": archetype.value},
                metrics={"tables_count": len(val_res.extracted_metadata.get("tables_defined", []))},
                evidence=[f"DATABASE.md validated at {doc_file}"],
                errors=val_res.errors,
                warnings=val_res.warnings,
                next_recommended_phases=[MethodologyId.API_SPEC, MethodologyId.AGENTS_SPEC],
            )

        name = context.project_name or "Project"

        if archetype == ApplicationArchetype.MINI:
            engine_desc = "- **Engine:** SQLite 3 (WAL Mode) / Embedded DuckDB\n- **Mode:** Single-file zero configuration"
            sql_schema = """CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    metadata JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);"""
            sql_index = "CREATE INDEX IF NOT EXISTS idx_items_name ON items(name);"
        elif archetype == ApplicationArchetype.MOBILE:
            engine_desc = "- **Engine:** SQLite / Room (Mobile) + PostgreSQL (Cloud Sync)\n- **Sync Tracking:** Dirty flags and logical tombstones"
            sql_schema = """CREATE TABLE IF NOT EXISTS local_records (
    id TEXT PRIMARY KEY,
    payload TEXT NOT NULL,
    synced_at TIMESTAMP,
    is_dirty INTEGER NOT NULL DEFAULT 1,
    is_deleted INTEGER NOT NULL DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);"""
            sql_index = "CREATE INDEX IF NOT EXISTS idx_records_sync ON local_records(is_dirty, synced_at);"
        elif archetype == ApplicationArchetype.AI:
            engine_desc = "- **Engine:** PostgreSQL 16+ with pgvector extension\n- **Index Type:** HNSW (Cosine distance)"
            sql_schema = """CREATE TABLE IF NOT EXISTS conversation_memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(1536),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);"""
            sql_index = """CREATE INDEX IF NOT EXISTS idx_memories_session ON conversation_memories(session_id);
CREATE INDEX IF NOT EXISTS idx_memories_embedding ON conversation_memories USING hnsw (embedding vector_cosine_ops);"""
        else:  # BIG / ENTERPRISE
            engine_desc = "- **Engine:** PostgreSQL 16+ Primary with Read-Replicas\n- **Isolation:** Read Committed / Repeatable Read"
            sql_schema = """CREATE TABLE IF NOT EXISTS tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    plan VARCHAR(64) NOT NULL DEFAULT 'ENTERPRISE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'MEMBER',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);"""
            sql_index = """CREATE INDEX IF NOT EXISTS idx_users_tenant ON users(tenant_id);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);"""

        template = f"""# DATABASE SPECIFICATION: {name} ({archetype.value} Archetype)

## 1. Database Engine & Entities
{engine_desc}

## 2. Schema & Tables
```sql
{sql_schema}
```

## 3. Indexes & Constraints
```sql
{sql_index}
```
"""
        doc_file.write_text(template, encoding="utf-8")
        val_res = validator.validate_file(doc_file, CanonicalDocType.DATABASE)

        return MethodologyResult(
            methodology_id=self.methodology_id,
            category=self.category,
            success=val_res.is_valid,
            status="GENERATED",
            summary=f"Generated DATABASE.md for {name} ({archetype.value} archetype).",
            generated_files=[doc_file],
            artifacts={"metadata": val_res.extracted_metadata, "archetype": archetype.value},
            metrics={"tables": 2, "indexes": 2},
            evidence=[f"Generated DATABASE.md at {doc_file}"],
            next_recommended_phases=[MethodologyId.API_SPEC, MethodologyId.AGENTS_SPEC],
        )


class ApiSpecMethodology(BaseMethodology):
    """Methodology 5: API.md Contract Specification."""

    @property
    def methodology_id(self) -> MethodologyId:
        return MethodologyId.API_SPEC

    @property
    def category(self) -> MethodologyCategory:
        return MethodologyCategory.FOUNDATION

    @property
    def primary_agent(self) -> str:
        return "@agent:backend-agent"

    @property
    def description(self) -> str:
        return "Establish contract-first API endpoints, schemas, authentication guards, and error taxonomy in docs/API.md."

    def execute(self, context: MethodologyContext) -> MethodologyResult:
        doc_file = resolve_canonical_doc_path(context, "API.md")
        validator = CanonicalDocumentValidator(context.workspace_root)
        archetype = infer_archetype(context)

        if doc_file.is_file():
            val_res = validator.validate_file(doc_file, CanonicalDocType.API)
            return MethodologyResult(
                methodology_id=self.methodology_id,
                category=self.category,
                success=val_res.is_valid,
                status="VERIFIED_EXISTING" if val_res.is_valid else "VALIDATION_FAILED",
                summary="Validated existing API.md.",
                generated_files=[doc_file],
                artifacts={"validation": val_res.to_dict(), "archetype": archetype.value},
                metrics={"endpoints_count": val_res.extracted_metadata.get("endpoints_count", 0)},
                evidence=[f"API.md validated at {doc_file}"],
                errors=val_res.errors,
                warnings=val_res.warnings,
                next_recommended_phases=[MethodologyId.AGENTS_SPEC, MethodologyId.IMPLEMENTATION_PLANNING],
            )

        name = context.project_name or "Project"

        if archetype == ApplicationArchetype.AI:
            endpoints = """### AI Streaming & Inference Operations
- `POST /api/v1/chat/completions` - Streaming chat with Server-Sent Events (SSE).
- `POST /api/v1/embeddings` - Generate vector embeddings for text chunks.
- `GET /api/v1/agents/health` - Health inspection of active specialist agent swarm.
- `GET /api/v1/health` - Core system health probe."""
        elif archetype == ApplicationArchetype.MOBILE:
            endpoints = """### Mobile Sync & Device Operations
- `POST /api/v1/mobile/sync/pull` - Fetch delta changes since last sync timestamp.
- `POST /api/v1/mobile/sync/push` - Push local offline mutations with conflict detection.
- `POST /api/v1/mobile/devices/register` - Register APNs / FCM push notification device token.
- `GET /api/v1/health` - Core system health probe."""
        else:  # MINI / BIG
            endpoints = """### Core Service Operations
- `GET /api/v1/health` - Core system health probe. Returns HTTP 200.
- `POST /api/v1/auth/register` - Create new user account.
- `POST /api/v1/auth/login` - Authenticate credentials and emit session token.
- `GET /api/v1/items` - List catalog items with pagination."""

        template = f"""# API SPECIFICATION: {name} ({archetype.value} Archetype)

## 1. API Overview & Authentication
- **Base URL:** `/api/v1`
- **Auth Scheme:** Bearer JWT in HttpOnly SameSite=Strict cookies / Mobile Token Header.

## 2. Endpoints
{endpoints}

## 3. Error Codes & Taxonomy
- `400 BAD_REQUEST`: Malformed request body or schema validation failure.
- `401 UNAUTHORIZED`: Missing or expired authentication token.
- `403 FORBIDDEN`: Insufficient role-based access control (RBAC) permissions.
- `404 NOT_FOUND`: Target resource does not exist.
- `409 CONFLICT`: Duplicate entity or optimistic lock concurrency collision.
- `500 INTERNAL_ERROR`: Unhandled server exception with redacted diagnostic correlation ID.
"""
        doc_file.write_text(template, encoding="utf-8")
        val_res = validator.validate_file(doc_file, CanonicalDocType.API)

        return MethodologyResult(
            methodology_id=self.methodology_id,
            category=self.category,
            success=val_res.is_valid,
            status="GENERATED",
            summary=f"Generated API.md for {name} ({archetype.value} archetype).",
            generated_files=[doc_file],
            artifacts={"metadata": val_res.extracted_metadata, "archetype": archetype.value},
            metrics={"endpoints": 4, "error_codes": 6},
            evidence=[f"Generated API.md at {doc_file}"],
            next_recommended_phases=[MethodologyId.AGENTS_SPEC, MethodologyId.IMPLEMENTATION_PLANNING],
        )


class AgentsSpecMethodology(BaseMethodology):
    """Methodology 6: AGENTS.md Governance Specification."""

    @property
    def methodology_id(self) -> MethodologyId:
        return MethodologyId.AGENTS_SPEC

    @property
    def category(self) -> MethodologyCategory:
        return MethodologyCategory.FOUNDATION

    @property
    def primary_agent(self) -> str:
        return "@agent:workforce-architect"

    @property
    def description(self) -> str:
        return "Codify specialist agent roster, boundaries, and governance rules in docs/AGENTS.md."

    def execute(self, context: MethodologyContext) -> MethodologyResult:
        doc_file = resolve_canonical_doc_path(context, "AGENTS.md")
        validator = CanonicalDocumentValidator(context.workspace_root)
        archetype = infer_archetype(context)

        if doc_file.is_file():
            val_res = validator.validate_file(doc_file, CanonicalDocType.AGENTS)
            return MethodologyResult(
                methodology_id=self.methodology_id,
                category=self.category,
                success=val_res.is_valid,
                status="VERIFIED_EXISTING" if val_res.is_valid else "VALIDATION_FAILED",
                summary="Validated existing AGENTS.md.",
                generated_files=[doc_file],
                artifacts={"validation": val_res.to_dict(), "archetype": archetype.value},
                metrics={"agents_count": len(val_res.extracted_metadata.get("agents_defined", []))},
                evidence=[f"AGENTS.md validated at {doc_file}"],
                errors=val_res.errors,
                warnings=val_res.warnings,
                next_recommended_phases=[MethodologyId.IMPLEMENTATION_PLANNING],
            )

        name = context.project_name or "Project"

        if archetype == ApplicationArchetype.AI:
            roster = """- `@agent:ai-architect`: Directs prompt models, vector store indexing, and context budgeting.
- `@agent:rag-engineer`: Configures embedding pipelines, HNSW retrieval, and semantic rerankers.
- `@agent:evaluator-agent`: Audits prompt outputs against hallucination guardrails and ground truth.
- `@agent:security-auditor`: Verifies prompt injection defenses and secret redaction."""
        elif archetype == ApplicationArchetype.MOBILE:
            roster = """- `@agent:mobile-architect`: Owns Flutter / React Native component structure and screen flows.
- `@agent:offline-sync-engineer`: Manages local SQLite/Room transactions and cloud delta sync.
- `@agent:mobile-qa-agent`: Automates widget tests, touch gesture assertions, and cold startup benchmarking."""
        elif archetype == ApplicationArchetype.MINI:
            roster = """- `@agent:solo-developer`: Implements core utility logic, argument parsing, and local state.
- `@agent:qa-verifier`: Runs regression tests, boundary condition checks, and linting."""
        else:  # BIG / ENTERPRISE
            roster = """- `@agent:product-architect`: High-level system topology, C4 models, and boundary enforcement.
- `@agent:frontend-lead`: Taste Skill v2.6.0 anti-slop UI components and WCAG AAA compliance.
- `@agent:backend-lead`: Modular transactional services, connection pooling, and API contracts.
- `@agent:data-architect`: 3NF schema modeling, composite B-tree indexes, and zero data loss migrations.
- `@agent:security-auditor`: STRIDE threat modeling, OWASP Top 10 mitigation, and secret scanning."""

        template = f"""# AGENTS SPECIFICATION: {name} ({archetype.value} Archetype)

## 1. Agent Roster & Workforce Assignment
{roster}

## 2. Permissions and Boundaries
- **Workspace Boundary:** All operations remain strictly bounded within the project root directory.
- **Secret Redaction:** Multi-pass redaction filters all tokens, API keys, and sensitive credentials from logs.
- **Deterministic Governance:** LLMs propose; deterministic verification tests and authorized human sign-offs decide.
"""
        doc_file.write_text(template, encoding="utf-8")
        val_res = validator.validate_file(doc_file, CanonicalDocType.AGENTS)

        return MethodologyResult(
            methodology_id=self.methodology_id,
            category=self.category,
            success=val_res.is_valid,
            status="GENERATED",
            summary=f"Generated AGENTS.md for {name} ({archetype.value} archetype).",
            generated_files=[doc_file],
            artifacts={"metadata": val_res.extracted_metadata, "archetype": archetype.value},
            metrics={"agents_defined": 3},
            evidence=[f"Generated AGENTS.md at {doc_file}"],
            next_recommended_phases=[MethodologyId.IMPLEMENTATION_PLANNING],
        )
