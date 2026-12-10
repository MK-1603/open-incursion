"""The 20 UI/UX Engineering Domains of OpenClone (v2.0 Master Architecture).

Centralizes the UI/UX Engineering Department covering:
01. Design Strategy & Product Discovery
02. UX Research & User Intelligence
03. Information Architecture
04. User Journey & Flow Engineering
05. Content Design & UX Writing
06. Wireframe Engineering
07. Visual Design Engineering
08. Design System Engineering
09. Typography & Color Engineering
10. Layout & Dimension Engineering
11. Component Engineering
12. Interaction & Motion Engineering
13. Responsive & Adaptive Engineering
14. Accessibility Engineering
15. AI UX Engineering
16. Data Visualization Engineering
17. Platform-Specific UX Engineering
18. Design Validation & Testing
19. Design Operations & Governance
20. UX Analytics & Continuous Optimization
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class UIUXDomainId(str, Enum):
    D01_DESIGN_STRATEGY = "01-design-strategy"
    D02_UX_RESEARCH = "02-ux-research"
    D03_INFORMATION_ARCHITECTURE = "03-information-architecture"
    D04_USER_JOURNEY_FLOW = "04-user-journey-flow-engineering"
    D05_CONTENT_DESIGN = "05-content-design-ux-writing"
    D06_WIREFRAME_ENGINEERING = "06-wireframe-engineering"
    D07_VISUAL_DESIGN = "07-visual-design-engineering"
    D08_DESIGN_SYSTEM_ENGINEERING = "08-design-system-engineering"
    D09_TYPOGRAPHY_COLOR = "09-typography-color-engineering"
    D10_LAYOUT_DIMENSION = "10-layout-dimension-engineering"
    D11_COMPONENT_ENGINEERING = "11-component-engineering"
    D12_INTERACTION_MOTION = "12-interaction-motion-engineering"
    D13_RESPONSIVE_ADAPTIVE = "13-responsive-adaptive-engineering"
    D14_ACCESSIBILITY_ENGINEERING = "14-accessibility-engineering"
    D15_AI_UX_ENGINEERING = "15-ai-ux-engineering"
    D16_DATA_VISUALIZATION = "16-data-visualization-engineering"
    D17_PLATFORM_SPECIFIC_UX = "17-platform-specific-ux-engineering"
    D18_DESIGN_VALIDATION = "18-design-validation-testing"
    D19_DESIGN_OPERATIONS = "19-design-operations-governance"
    D20_UX_ANALYTICS = "20-ux-analytics-optimization"


@dataclass
class UIUXDomainDefinition:
    """Canonical specification for one of the 20 UI/UX Engineering Domains."""
    domain_id: UIUXDomainId
    title: str
    lead_role: str
    description: str
    responsibilities: List[str]
    inputs: List[str]
    outputs: List[str]
    skills: List[str]
    dependencies: List[UIUXDomainId] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "domain_id": self.domain_id.value,
            "title": self.title,
            "lead_role": self.lead_role,
            "description": self.description,
            "responsibilities": self.responsibilities,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "skills": self.skills,
            "dependencies": [d.value for d in self.dependencies],
        }


CANONICAL_UIUX_DOMAINS: Dict[UIUXDomainId, UIUXDomainDefinition] = {
    UIUXDomainId.D01_DESIGN_STRATEGY: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D01_DESIGN_STRATEGY,
        title="Design Strategy & Product Discovery",
        lead_role="Principal UI/UX Architect",
        description="Aligns product vision, target audience, business goals, and competitive UX differentiation into an actionable design strategy.",
        responsibilities=[
            "Establish product archetype (SaaS, Mobile, Developer Tool, AI Swarm).",
            "Define visual aesthetic direction (Obsidian Luxury, Swiss Minimalist, Technical Utility).",
            "Formulate measurable UX KPIs (Task Completion Time, Error Rates, Cognitive Load).",
        ],
        inputs=["Business Requirements", "Market Context", "Product Archetype"],
        outputs=["PRODUCT_DESIGN_BRIEF.md", "UX Vision Document"],
        skills=["product-discovery", "design-taste-frontend", "ux-pro"],
        dependencies=[],
    ),
    UIUXDomainId.D02_UX_RESEARCH: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D02_UX_RESEARCH,
        title="UX Research & User Intelligence",
        lead_role="UX Researcher",
        description="Conducts discovery, user problem framing, behavioral modeling, Jobs-To-Be-Done (JTBD), and persona definitions.",
        responsibilities=[
            "Formulate Jobs-To-Be-Done and real-world user constraints.",
            "Map user pain points and workflow bottlenecks.",
            "Validate mental models for technical and operational users.",
        ],
        inputs=["PRODUCT_DESIGN_BRIEF.md", "User Interviews", "Analytics Data"],
        outputs=["USER_RESEARCH_REPORT.md", "JTBD Matrix"],
        skills=["ux-pro"],
        dependencies=[UIUXDomainId.D01_DESIGN_STRATEGY],
    ),
    UIUXDomainId.D03_INFORMATION_ARCHITECTURE: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D03_INFORMATION_ARCHITECTURE,
        title="Information Architecture",
        lead_role="Information Architect",
        description="Structures global navigation hierarchies, taxonomy, mental models, and content classification.",
        responsibilities=[
            "Design site maps, navigation drawer trees, and breadcrumb structures.",
            "Classify content into primary, secondary, and contextual tiers.",
            "Eliminate dead ends and keep click depth <= 3 clicks.",
        ],
        inputs=["USER_RESEARCH_REPORT.md", "Product Features List"],
        outputs=["INFORMATION_ARCHITECTURE.md", "Sitemap Tree"],
        skills=["ux-pro"],
        dependencies=[UIUXDomainId.D02_UX_RESEARCH],
    ),
    UIUXDomainId.D04_USER_JOURNEY_FLOW: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D04_USER_JOURNEY_FLOW,
        title="User Journey & Flow Engineering",
        lead_role="User Flow Designer",
        description="Constructs end-to-end user journeys, decision trees, task completion pathways, and guaranteed error recovery routes.",
        responsibilities=[
            "Construct end-to-end user journey diagrams with branching logic.",
            "Ensure recovery paths for every potential error or network failure.",
            "Map authentication, permission gating, and empty state transitions.",
        ],
        inputs=["INFORMATION_ARCHITECTURE.md", "JTBD Matrix"],
        outputs=["USER_PERSONAS_AND_JOURNEYS.md", "USER_FLOW_SPECIFICATION.md"],
        skills=["ux-pro"],
        dependencies=[UIUXDomainId.D03_INFORMATION_ARCHITECTURE],
    ),
    UIUXDomainId.D05_CONTENT_DESIGN: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D05_CONTENT_DESIGN,
        title="Content Design & UX Writing",
        lead_role="Content Strategist",
        description="Authors concise, truthful, human-crafted microcopy, action labels, empty states, and compassionate error recovery guidance.",
        responsibilities=[
            "Eliminate generic AI buzzwords (e.g. 'Unleash Power', 'Magical Experience').",
            "Write clear, actionable error messages with recovery links.",
            "Standardize terminology glossary across all views and buttons.",
        ],
        inputs=["USER_FLOW_SPECIFICATION.md"],
        outputs=["SCREEN_CONTENT_SPECIFICATION.md", "UX Microcopy Inventory"],
        skills=["ux-pro", "design-taste-frontend"],
        dependencies=[UIUXDomainId.D04_USER_JOURNEY_FLOW],
    ),
    UIUXDomainId.D06_WIREFRAME_ENGINEERING: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D06_WIREFRAME_ENGINEERING,
        title="Wireframe Engineering",
        lead_role="Wireframe Architect",
        description="Creates structural blueprints, component zoning, and responsive layout wireframes without visual styling distraction.",
        responsibilities=[
            "Define layout zoning for desktop (1440px), tablet (1024px), and mobile (390px).",
            "Position essential inputs, primary CTA anchors, and telemetry feeds.",
            "Produce low-fidelity macro layouts and high-fidelity dimensional compositions.",
        ],
        inputs=["SCREEN_CONTENT_SPECIFICATION.md"],
        outputs=["LOW_FIDELITY_WIREFRAMES.md", "HIGH_FIDELITY_WIREFRAMES.md"],
        skills=["ux-pro", "responsive-engineering"],
        dependencies=[UIUXDomainId.D05_CONTENT_DESIGN],
    ),
    UIUXDomainId.D07_VISUAL_DESIGN: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D07_VISUAL_DESIGN,
        title="Visual Design Engineering",
        lead_role="Senior UI Designer",
        description="Crafts high-fidelity visual representations, obsidian surfaces, specular edge highlights, and luxury aesthetic details.",
        responsibilities=[
            "Curate moodboards and establish visual aesthetic style.",
            "Implement obsidian surface elevation hierarchy (#050506 canvas, #111114 card).",
            "Incorporate genuine vector iconography and authentic interface fragments.",
        ],
        inputs=["HIGH_FIDELITY_WIREFRAMES.md", "PRODUCT_DESIGN_BRIEF.md"],
        outputs=["VISUAL_DIRECTION.md", "HIGH_FIDELITY_UI_SPECIFICATION.md"],
        skills=["design-taste-frontend", "design-system-engineering"],
        dependencies=[UIUXDomainId.D06_WIREFRAME_ENGINEERING],
    ),
    UIUXDomainId.D08_DESIGN_SYSTEM_ENGINEERING: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D08_DESIGN_SYSTEM_ENGINEERING,
        title="Design System Engineering",
        lead_role="Design Systems Engineer",
        description="Architects the 3-tier token hierarchy (Primitive -> Semantic -> Component), theme switching, and CSS variables.",
        responsibilities=[
            "Maintain centralized token registry with versioning and circular reference checks.",
            "Provide light, dark, and system theme mode persistence.",
            "Compile design tokens into CSS variables, Tailwind configs, and JSON artifacts.",
        ],
        inputs=["VISUAL_DIRECTION.md"],
        outputs=["DESIGN_SYSTEM.md", "CSS Theme Custom Properties", "Tailwind Theme Extension"],
        skills=["design-system-engineering"],
        dependencies=[UIUXDomainId.D07_VISUAL_DESIGN],
    ),
    UIUXDomainId.D09_TYPOGRAPHY_COLOR: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D09_TYPOGRAPHY_COLOR,
        title="Typography & Color Engineering",
        lead_role="Typography & Color Specialist",
        description="Manages 18-token modular type scales, negative tracking, tabular numerics, and multi-color-space OKLCH color palettes.",
        responsibilities=[
            "Calculate exact WCAG relative luminance and contrast ratios (>= 4.5:1 text, >= 14:1 obsidian).",
            "Generate 50-950 color steps with perceptual lightness grading.",
            "Enforce tight negative header tracking and tabular numerics for real-time telemetry.",
        ],
        inputs=["DESIGN_SYSTEM.md"],
        outputs=["Color Token Palette", "Typography Token Scale", "WCAG Contrast Audit"],
        skills=["typography-standards", "design-system-engineering"],
        dependencies=[UIUXDomainId.D08_DESIGN_SYSTEM_ENGINEERING],
    ),
    UIUXDomainId.D10_LAYOUT_DIMENSION: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D10_LAYOUT_DIMENSION,
        title="Layout & Dimension Engineering",
        lead_role="Layout Engineer",
        description="Executes Flexbox, CSS Grid, container queries, exact bounding boxes, and the 22-step spatial scale.",
        responsibilities=[
            "Implement CSS Grid systems with consistent gap tokens.",
            "Enforce maximum content boundaries (compact: 448px, standard: 896px, dashboard: 1280px).",
            "Govern Z-index stacking context tiers (0-1000).",
        ],
        inputs=["HIGH_FIDELITY_WIREFRAMES.md", "DESIGN_SYSTEM.md"],
        outputs=["Layout Grid Templates", "22-Step Spacing Constraint Matrix"],
        skills=["responsive-engineering", "frontend-engineering"],
        dependencies=[UIUXDomainId.D08_DESIGN_SYSTEM_ENGINEERING],
    ),
    UIUXDomainId.D11_COMPONENT_ENGINEERING: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D11_COMPONENT_ENGINEERING,
        title="Component Engineering",
        lead_role="Component Architect",
        description="Specifies granular component contracts, dimensional bounds, variants, and complete 15-state operational coverage.",
        responsibilities=[
            "Specify button, input, card, modal, and data table variants.",
            "Define explicit dimensions (sm: 28px, md: 36px, lg: 44px, xl: 52px).",
            "Enforce strict prop contracts, slots, and accessible composability.",
        ],
        inputs=["DESIGN_SYSTEM.md", "HIGH_FIDELITY_UI_SPECIFICATION.md"],
        outputs=["Component Specification Library", "Component Props Contracts"],
        skills=["design-system-engineering", "frontend-engineering"],
        dependencies=[UIUXDomainId.D10_LAYOUT_DIMENSION],
    ),
    UIUXDomainId.D12_INTERACTION_MOTION: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D12_INTERACTION_MOTION,
        title="Interaction & Motion Engineering",
        lead_role="Motion Designer",
        description="Engineers discrete interaction states, 1px active press depression, and 60fps compositor spring physics.",
        responsibilities=[
            "Animate strictly 'transform' and 'opacity' to prevent layout thrashing.",
            "Implement snappy (400/30) and smooth (260/24) harmonic springs.",
            "Enforce prefers-reduced-motion instant cut fallbacks.",
        ],
        inputs=["Component Specification Library"],
        outputs=["INTERACTION_AND_MOTION_SPECIFICATION.md", "Spring Animation Library"],
        skills=["motion-design", "design-taste-frontend"],
        dependencies=[UIUXDomainId.D11_COMPONENT_ENGINEERING],
    ),
    UIUXDomainId.D13_RESPONSIVE_ADAPTIVE: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D13_RESPONSIVE_ADAPTIVE,
        title="Responsive & Adaptive Engineering",
        lead_role="Responsive Design Engineer",
        description="Governs multi-viewport adaptations, fluid layouts, touch targets (>= 48px), and mobile-first ergonomics.",
        responsibilities=[
            "Enforce 48px minimum touch targets on mobile viewports.",
            "Adapt layouts seamlessly across 320px, 390px, 768px, 1024px, 1440px, and ultrawide.",
            "Eliminate horizontal scroll overflows and restructure desktop tables into mobile summary cards.",
        ],
        inputs=["HIGH_FIDELITY_UI_SPECIFICATION.md"],
        outputs=["Responsive Breakpoint Matrix", "Touch Target Audit Report"],
        skills=["responsive-engineering"],
        dependencies=[UIUXDomainId.D11_COMPONENT_ENGINEERING],
    ),
    UIUXDomainId.D14_ACCESSIBILITY_ENGINEERING: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D14_ACCESSIBILITY_ENGINEERING,
        title="Accessibility Engineering",
        lead_role="Accessibility Auditor",
        description="Validates WCAG 2.2 AA/AAA compliance, screen reader tree, ARIA attributes, and keyboard focus traps.",
        responsibilities=[
            "Verify minimum 4.5:1 text contrast (7:1 for obsidian luxury text).",
            "Ensure full keyboard navigation with visible 2px focus indicators.",
            "Validate semantic landmarks and ARIA live regions for streaming content.",
        ],
        inputs=["HIGH_FIDELITY_UI_SPECIFICATION.md", "Color Token Palette"],
        outputs=["WCAG 2.2 Compliance Audit", "Accessibility Remediation Plan"],
        skills=["accessibility-engineering"],
        dependencies=[UIUXDomainId.D09_TYPOGRAPHY_COLOR],
    ),
    UIUXDomainId.D15_AI_UX_ENGINEERING: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D15_AI_UX_ENGINEERING,
        title="AI UX Engineering",
        lead_role="AI UX Architect",
        description="Designs streaming markdown feeds, agent reasoning collapsibles, prompt command decks, citations, and human-in-the-loop sign-offs.",
        responsibilities=[
            "Design streaming token rendering with non-flickering cursor.",
            "Construct collapsible reasoning drawers showing agent thoughts and tool arguments.",
            "Integrate cryptographic approval digest badges for high-risk operations.",
        ],
        inputs=["HIGH_FIDELITY_UI_SPECIFICATION.md"],
        outputs=["AI Interface Blueprint", "Human-in-the-Loop Interaction Specification"],
        skills=["ai-engineering", "design-taste-frontend"],
        dependencies=[UIUXDomainId.D11_COMPONENT_ENGINEERING],
    ),
    UIUXDomainId.D16_DATA_VISUALIZATION: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D16_DATA_VISUALIZATION,
        title="Data Visualization Engineering",
        lead_role="Data Visualization Specialist",
        description="Designs accessible SVG sparklines, time-series charts, tabular data grids, and real-time telemetry gauges.",
        responsibilities=[
            "Ensure accessible color palettes for multi-series charts.",
            "Enforce tabular numeric alignment (`tabular-nums`) for jitter-free real-time updates.",
            "Design empty and partial data fallbacks for all chart containers.",
        ],
        inputs=["DESIGN_SYSTEM.md", "Component Specification Library"],
        outputs=["Data Visualization Standards", "Telemetry Widget Blueprint"],
        skills=["data-engineering", "design-system-engineering"],
        dependencies=[UIUXDomainId.D11_COMPONENT_ENGINEERING],
    ),
    UIUXDomainId.D17_PLATFORM_SPECIFIC_UX: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D17_PLATFORM_SPECIFIC_UX,
        title="Platform-Specific UX Engineering",
        lead_role="Platform UX Specialist",
        description="Adapts interface patterns to native platform conventions across Web, PWA, iOS, Android, and Desktop.",
        responsibilities=[
            "Respect iOS safe-area insets (`env(safe-area-inset-bottom)`).",
            "Configure Android back-gesture ergonomics and PWA offline manifests.",
            "Integrate desktop hotkeys (`Cmd+K`, `Esc`) and multi-window windowing bounds.",
        ],
        inputs=["Component Specification Library"],
        outputs=["Platform Adaptation Matrix", "Native Gesture Specification"],
        skills=["responsive-engineering", "frontend-engineering"],
        dependencies=[UIUXDomainId.D13_RESPONSIVE_ADAPTIVE],
    ),
    UIUXDomainId.D18_DESIGN_VALIDATION: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D18_DESIGN_VALIDATION,
        title="Design Validation & Testing",
        lead_role="Design QA Engineer",
        description="Performs automated headless CDP browser audits, 6 quality checkpoints, and anti-pattern enforcement.",
        responsibilities=[
            "Evaluate Checkpoints A through F across the 16 design phases.",
            "Scan for the 28 outdated design anti-patterns (AP-001 to AP-028).",
            "Verify finish gate compliance (`scripts/gate.mjs -> GATE: PASS`).",
        ],
        inputs=["HIGH_FIDELITY_UI_SPECIFICATION.md", "DESIGN_SYSTEM.md"],
        outputs=["DESIGN_VALIDATION_REPORT.md", "Checkpoint Evaluation Scorecards"],
        skills=["testing-verification", "design-taste-frontend"],
        dependencies=[UIUXDomainId.D14_ACCESSIBILITY_ENGINEERING, UIUXDomainId.D12_INTERACTION_MOTION],
    ),
    UIUXDomainId.D19_DESIGN_OPERATIONS: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D19_DESIGN_OPERATIONS,
        title="Design Operations & Governance",
        lead_role="Design Governance Lead",
        description="Governs design decision records (DDRs), token versioning, component change impact analysis, and developer handoff packages.",
        responsibilities=[
            "Track design decision records (DDRs) with rationale and impact analysis.",
            "Assemble production developer handoff package with token code exports.",
            "Manage design debt and token deprecation lifecycles.",
        ],
        inputs=["DESIGN_VALIDATION_REPORT.md", "DESIGN_SYSTEM.md"],
        outputs=["DESIGN_HANDOFF_PACKAGE.md", "Design Decision Records"],
        skills=["design-system-engineering", "frontend-engineering"],
        dependencies=[UIUXDomainId.D18_DESIGN_VALIDATION],
    ),
    UIUXDomainId.D20_UX_ANALYTICS: UIUXDomainDefinition(
        domain_id=UIUXDomainId.D20_UX_ANALYTICS,
        title="UX Analytics & Continuous Optimization",
        lead_role="UX Optimization Specialist",
        description="Directs post-launch user telemetry, funnel completion analysis, Core Web Vitals audits, and continuous design experimentation.",
        responsibilities=[
            "Monitor Core Web Vitals (CLS < 0.05, INP < 150ms, LCP < 1.5s).",
            "Analyze user task completion drop-offs without invading user privacy.",
            "Formulate evidence-based design optimization proposals for the next iteration.",
        ],
        inputs=["Production User Telemetry", "DESIGN_HANDOFF_PACKAGE.md"],
        outputs=["UX Analytics & Optimization Report", "Continuous Iteration Plan"],
        skills=["performance-engineering", "ux-pro"],
        dependencies=[UIUXDomainId.D19_DESIGN_OPERATIONS],
    ),
}
