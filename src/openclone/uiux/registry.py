"""Centralized UI/UX Engineering Intelligence System Registry (v2.0).

Coordinates the 16 Centralized Subsystem Registries:
01. Design Lifecycle Registry (16 Phases, 6 Stages)
02. Design System Registry (Tokens, Themes)
03. Design Token Registry (Color, Typography, Spacing, Elevation)
04. Component Registry (Catalog, 15 States, Dimensions)
05. Design Pattern Registry (14 Modern Patterns)
06. Anti-Pattern Registry (28 Outdated Patterns)
07. Agent Registry (Specialized Roles)
08. Skill Registry (UI/UX Engineering Skills)
09. Workflow Registry (Modes A, B, C)
10. Quality Standards Registry (Gate & Checkpoints)
11. UI State Registry (15 Canonical Operational States)
12. Accessibility Registry (WCAG 2.2 AA Rules)
13. Platform Guidelines Registry (Web, iOS, Android, Desktop)
14. UX Research Registry (JTBD, Personas)
15. Design Decision Registry (DDRs)
16. Design Validation Registry (Audit Scorecards)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from openclone.uiux.domains import CANONICAL_UIUX_DOMAINS, UIUXDomainDefinition, UIUXDomainId
from openclone.uiux.phases import CANONICAL_DESIGN_PHASES, DesignPhaseDefinition, DesignPhaseId
from openclone.uiux.tokens import (
    BUTTON_DIMENSIONS,
    CANONICAL_SPACING_SCALE,
    CANONICAL_TYPOGRAPHY_SCALE,
    CANONICAL_UI_STATES,
    ColorEngine,
    ColorToken,
    CONTAINER_MAX_WIDTHS,
    ELEVATION_SHADOWS,
    INPUT_DIMENSIONS,
    UIState,
    UIStateSpecification,
    TypographyToken,
)
from openclone.uiux.components import CANONICAL_COMPONENT_CATALOG, ComponentSpec
from openclone.uiux.workflows import CANONICAL_UIUX_WORKFLOWS, UIUXWorkflow, UIUXWorkflowType
from openclone.uiux.anti_patterns import CANONICAL_ANTI_PATTERNS, AntiPatternDefinition, AntiPatternScanner
from openclone.uiux.patterns import CANONICAL_DESIGN_PATTERNS, ModernDesignPattern
from openclone.uiux.gate import DesignQualityGate, QualityCheckpointId, design_quality_gate
from openclone.uiux.specialized import (
    AIUXSpecification,
    CANONICAL_CHART_SPECS,
    CANONICAL_PLATFORM_SPECS,
    DataVizChartSpec,
    FormUXRules,
    PlatformUXSpec,
    TargetPlatform,
)
from openclone.uiux.analytics import (
    DesignImprovementProposal,
    PostLaunchUXIntelligenceEngine,
    UXInteractionTelemetry,
)


@dataclass
class UIUXSpecialistAgent:
    """Specialized UI/UX Agent Role definition."""
    agent_id: str
    name: str
    title: str
    lead_domain: UIUXDomainId
    description: str
    primary_skills: List[str]
    input_artifacts: List[str]
    output_artifacts: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "title": self.title,
            "lead_domain": self.lead_domain.value,
            "description": self.description,
            "skills": self.primary_skills,
            "inputs": self.input_artifacts,
            "outputs": self.output_artifacts,
        }


CANONICAL_UIUX_AGENTS: Dict[str, UIUXSpecialistAgent] = {
    "@agent:uiux-principal-architect": UIUXSpecialistAgent(
        agent_id="@agent:uiux-principal-architect",
        name="UI/UX Principal Architect",
        title="Department Lead",
        lead_domain=UIUXDomainId.D01_DESIGN_STRATEGY,
        description="Leads the UI/UX Engineering Department, orchestrating end-to-end design strategy, brand aesthetics, and cross-domain reviews.",
        primary_skills=["design-taste-frontend", "ux-pro"],
        input_artifacts=["docs/PRD.md"],
        output_artifacts=["PRODUCT_DESIGN_BRIEF.md", "docs/DESIGN.md"],
    ),
    "@agent:ux-researcher": UIUXSpecialistAgent(
        agent_id="@agent:ux-researcher",
        name="UX Research Agent",
        title="Research Specialist",
        lead_domain=UIUXDomainId.D02_UX_RESEARCH,
        description="Frames user problems, defines user personas, maps real-world environmental constraints, and formulates Jobs-To-Be-Done.",
        primary_skills=["ux-pro"],
        input_artifacts=["PRODUCT_DESIGN_BRIEF.md"],
        output_artifacts=["USER_RESEARCH_REPORT.md", "JTBD Matrix"],
    ),
    "@agent:information-architect": UIUXSpecialistAgent(
        agent_id="@agent:information-architect",
        name="Information Architect",
        title="IA Specialist",
        lead_domain=UIUXDomainId.D03_INFORMATION_ARCHITECTURE,
        description="Structures global navigation hierarchies, site taxonomy, mental models, and content classification.",
        primary_skills=["ux-pro"],
        input_artifacts=["USER_RESEARCH_REPORT.md"],
        output_artifacts=["INFORMATION_ARCHITECTURE.md", "Sitemap"],
    ),
    "@agent:user-journey-designer": UIUXSpecialistAgent(
        agent_id="@agent:user-journey-designer",
        name="User Journey Designer",
        title="Experience Touchpoint Specialist",
        lead_domain=UIUXDomainId.D04_USER_JOURNEY_FLOW,
        description="Maps behavioral user personas, emotional touchpoints, and step-by-step journeys for critical tasks.",
        primary_skills=["ux-pro"],
        input_artifacts=["INFORMATION_ARCHITECTURE.md"],
        output_artifacts=["USER_PERSONAS_AND_JOURNEYS.md"],
    ),
    "@agent:user-flow-designer": UIUXSpecialistAgent(
        agent_id="@agent:user-flow-designer",
        name="User Flow Designer",
        title="Task Flow Specialist",
        lead_domain=UIUXDomainId.D04_USER_JOURNEY_FLOW,
        description="Maps end-to-end decision trees, form friction minimization, and guaranteed recovery paths for all edge cases.",
        primary_skills=["ux-pro"],
        input_artifacts=["USER_PERSONAS_AND_JOURNEYS.md"],
        output_artifacts=["USER_FLOW_SPECIFICATION.md"],
    ),
    "@agent:content-strategist": UIUXSpecialistAgent(
        agent_id="@agent:content-strategist",
        name="Content Strategist",
        title="UX Writing Specialist",
        lead_domain=UIUXDomainId.D05_CONTENT_DESIGN,
        description="Authors plain, human-crafted microcopy, action labels, empty states, and compassionate error recovery guidance.",
        primary_skills=["ux-pro", "design-taste-frontend"],
        input_artifacts=["USER_FLOW_SPECIFICATION.md"],
        output_artifacts=["SCREEN_CONTENT_SPECIFICATION.md"],
    ),
    "@agent:wireframe-architect": UIUXSpecialistAgent(
        agent_id="@agent:wireframe-architect",
        name="Wireframe Architect",
        title="Structural Layout Specialist",
        lead_domain=UIUXDomainId.D06_WIREFRAME_ENGINEERING,
        description="Builds low-fidelity structural blueprints and responsive zoning at 1440, 1024, and 390 viewports.",
        primary_skills=["ux-pro", "responsive-engineering"],
        input_artifacts=["SCREEN_CONTENT_SPECIFICATION.md"],
        output_artifacts=["LOW_FIDELITY_WIREFRAMES.md", "HIGH_FIDELITY_WIREFRAMES.md"],
    ),
    "@agent:design-direction-specialist": UIUXSpecialistAgent(
        agent_id="@agent:design-direction-specialist",
        name="Design Direction Specialist",
        title="Aesthetic Strategy Specialist",
        lead_domain=UIUXDomainId.D07_VISUAL_DESIGN,
        description="Curates visual references, selects design styles, and governs anti-slop rules before implementation.",
        primary_skills=["design-taste-frontend", "design-system-engineering"],
        input_artifacts=["HIGH_FIDELITY_WIREFRAMES.md"],
        output_artifacts=["VISUAL_DIRECTION.md"],
    ),
    "@agent:ui-designer": UIUXSpecialistAgent(
        agent_id="@agent:ui-designer",
        name="UI Designer",
        title="Visual Interface Specialist",
        lead_domain=UIUXDomainId.D07_VISUAL_DESIGN,
        description="Crafts obsidian surfaces, top specular highlights, authentic typography, and genuine vector icons.",
        primary_skills=["design-taste-frontend", "design-system-engineering"],
        input_artifacts=["VISUAL_DIRECTION.md", "DESIGN_SYSTEM.md"],
        output_artifacts=["HIGH_FIDELITY_UI_SPECIFICATION.md"],
    ),
    "@agent:typography-specialist": UIUXSpecialistAgent(
        agent_id="@agent:typography-specialist",
        name="Typography Specialist",
        title="Type & Hierarchy Specialist",
        lead_domain=UIUXDomainId.D09_TYPOGRAPHY_COLOR,
        description="Manages modular type scales, negative tracking, line heights, and tabular numeric telemetry.",
        primary_skills=["typography-standards"],
        input_artifacts=["DESIGN_SYSTEM.md"],
        output_artifacts=["Typography Token Scale"],
    ),
    "@agent:color-system-specialist": UIUXSpecialistAgent(
        agent_id="@agent:color-system-specialist",
        name="Color System Specialist",
        title="Palette & Contrast Specialist",
        lead_domain=UIUXDomainId.D09_TYPOGRAPHY_COLOR,
        description="Calculates WCAG relative luminance, 50-950 scale steps, and multi-format (HEX, RGB, HSL, OKLCH) color palettes.",
        primary_skills=["design-system-engineering"],
        input_artifacts=["DESIGN_SYSTEM.md"],
        output_artifacts=["Color Token Palette"],
    ),
    "@agent:design-system-engineer": UIUXSpecialistAgent(
        agent_id="@agent:design-system-engineer",
        name="Design System Engineer",
        title="Token & Theme Specialist",
        lead_domain=UIUXDomainId.D08_DESIGN_SYSTEM_ENGINEERING,
        description="Maintains 3-tier token hierarchy, dark/light theme switching, and compiles CSS variables and Tailwind themes.",
        primary_skills=["design-system-engineering"],
        input_artifacts=["Color Token Palette", "Typography Token Scale"],
        output_artifacts=["DESIGN_SYSTEM.md"],
    ),
    "@agent:component-architect": UIUXSpecialistAgent(
        agent_id="@agent:component-architect",
        name="Component Architect",
        title="Component Contract Specialist",
        lead_domain=UIUXDomainId.D11_COMPONENT_ENGINEERING,
        description="Defines reusable component specifications, dimensional bounds, variants, and complete 15-state operational matrices.",
        primary_skills=["design-system-engineering", "frontend-engineering"],
        input_artifacts=["DESIGN_SYSTEM.md"],
        output_artifacts=["Component Specification Library"],
    ),
    "@agent:responsive-design-engineer": UIUXSpecialistAgent(
        agent_id="@agent:responsive-design-engineer",
        name="Responsive Design Engineer",
        title="Multi-Device Layout Specialist",
        lead_domain=UIUXDomainId.D13_RESPONSIVE_ADAPTIVE,
        description="Ensures seamless adaptation across mobile, tablet, and desktop with 48px touch target compliance.",
        primary_skills=["responsive-engineering"],
        input_artifacts=["Component Specification Library"],
        output_artifacts=["Responsive Breakpoint Matrix"],
    ),
    "@agent:motion-designer": UIUXSpecialistAgent(
        agent_id="@agent:motion-designer",
        name="Motion Designer",
        title="Spring Physics Specialist",
        lead_domain=UIUXDomainId.D12_INTERACTION_MOTION,
        description="Implements 60fps compositor-only springs, hero choreography, and prefers-reduced-motion accessibility fallbacks.",
        primary_skills=["motion-design"],
        input_artifacts=["Component Specification Library"],
        output_artifacts=["INTERACTION_AND_MOTION_SPECIFICATION.md"],
    ),
    "@agent:prototype-engineer": UIUXSpecialistAgent(
        agent_id="@agent:prototype-engineer",
        name="Prototype Engineer",
        title="Interactive Prototyping Specialist",
        lead_domain=UIUXDomainId.D12_INTERACTION_MOTION,
        description="Models view transitions, modal focus traps, Command Palette triggers, and asynchronous state simulation.",
        primary_skills=["frontend-engineering", "motion-design"],
        input_artifacts=["INTERACTION_AND_MOTION_SPECIFICATION.md"],
        output_artifacts=["INTERACTIVE_PROTOTYPE_SPECIFICATION.md"],
    ),
    "@agent:accessibility-auditor": UIUXSpecialistAgent(
        agent_id="@agent:accessibility-auditor",
        name="Accessibility Auditor",
        title="WCAG 2.2 Specialist",
        lead_domain=UIUXDomainId.D14_ACCESSIBILITY_ENGINEERING,
        description="Verifies WCAG 2.2 AA/AAA contrast ratios (>= 4.5:1), keyboard tab-walk traps, and semantic ARIA tree.",
        primary_skills=["accessibility-engineering"],
        input_artifacts=["HIGH_FIDELITY_UI_SPECIFICATION.md"],
        output_artifacts=["WCAG Compliance Audit"],
    ),
    "@agent:ai-ux-architect": UIUXSpecialistAgent(
        agent_id="@agent:ai-ux-architect",
        name="AI UX Architect",
        title="Agentic Swarm UX Specialist",
        lead_domain=UIUXDomainId.D15_AI_UX_ENGINEERING,
        description="Architects streaming token rendering, reasoning collapsibles, citations, and human-in-the-loop approval workflows.",
        primary_skills=["ai-engineering", "design-taste-frontend"],
        input_artifacts=["HIGH_FIDELITY_UI_SPECIFICATION.md"],
        output_artifacts=["AI Interface Blueprint"],
    ),
    "@agent:design-qa-engineer": UIUXSpecialistAgent(
        agent_id="@agent:design-qa-engineer",
        name="Design QA Engineer",
        title="Validation & Checkpoint Specialist",
        lead_domain=UIUXDomainId.D18_DESIGN_VALIDATION,
        description="Performs automated headless CDP browser testing, visual regression audits, and anti-pattern enforcement.",
        primary_skills=["testing-verification", "design-taste-frontend"],
        input_artifacts=["HIGH_FIDELITY_UI_SPECIFICATION.md"],
        output_artifacts=["DESIGN_VALIDATION_REPORT.md"],
    ),
    "@agent:design-handoff-specialist": UIUXSpecialistAgent(
        agent_id="@agent:design-handoff-specialist",
        name="Design Handoff Specialist",
        title="Developer Handoff Lead",
        lead_domain=UIUXDomainId.D19_DESIGN_OPERATIONS,
        description="Compiles production design tokens, CSS variable sheets, component props, and developer checklists for frontend teams.",
        primary_skills=["frontend-engineering", "design-system-engineering"],
        input_artifacts=["DESIGN_VALIDATION_REPORT.md"],
        output_artifacts=["DESIGN_HANDOFF_PACKAGE.md"],
    ),
    "@agent:ux-optimization-specialist": UIUXSpecialistAgent(
        agent_id="@agent:ux-optimization-specialist",
        name="UX Optimization Specialist",
        title="Analytics & Continuous Improvement Specialist",
        lead_domain=UIUXDomainId.D20_UX_ANALYTICS,
        description="Audits post-launch user telemetry, Core Web Vitals, and form drop-offs to generate structured continuous design iterations.",
        primary_skills=["performance-engineering", "ux-pro"],
        input_artifacts=["Production User Telemetry"],
        output_artifacts=["UX Analytics & Optimization Report"],
    ),
}


class UIUXEngineeringRegistry:
    """Master Centralized Registry managing the 16 specialized UI/UX registries."""

    def __init__(self):
        # 1. Lifecycle Registry
        self.phases = CANONICAL_DESIGN_PHASES
        # 2. Domain Registry
        self.domains = CANONICAL_UIUX_DOMAINS
        # 3. Agent Registry
        self.agents = CANONICAL_UIUX_AGENTS
        # 4. Component Registry
        self.components = CANONICAL_COMPONENT_CATALOG
        # 5. Workflow Registry
        self.workflows = CANONICAL_UIUX_WORKFLOWS
        # 6. Anti-Pattern Registry
        self.anti_patterns = CANONICAL_ANTI_PATTERNS
        # 7. Pattern Registry
        self.patterns = CANONICAL_DESIGN_PATTERNS
        # 8. State Registry (15 states)
        self.ui_states = CANONICAL_UI_STATES
        # 9. Quality Gate
        self.gate = design_quality_gate
        # 10. Post-Launch Analytics Engine
        self.analytics = PostLaunchUXIntelligenceEngine()
        # 11. Specialized Specifications
        self.ai_ux = AIUXSpecification()
        self.chart_specs = CANONICAL_CHART_SPECS
        self.form_rules = FormUXRules()
        self.platform_specs = CANONICAL_PLATFORM_SPECS

    def list_domains(self) -> List[Dict[str, Any]]:
        return [d.to_dict() for d in self.domains.values()]

    def list_phases(self) -> List[Dict[str, Any]]:
        return [p.to_dict() for p in self.phases.values()]

    def list_agents(self) -> List[Dict[str, Any]]:
        return [a.to_dict() for a in self.agents.values()]

    def list_components(self) -> List[Dict[str, Any]]:
        return [c.to_dict() for c in self.components.values()]

    def list_anti_patterns(self) -> List[Dict[str, Any]]:
        return [p.to_dict() for p in self.anti_patterns.values()]

    def list_patterns(self) -> List[Dict[str, Any]]:
        return [p.to_dict() for p in self.patterns.values()]

    def list_ui_states(self) -> List[str]:
        return [s.value for s in self.ui_states.keys()]


# Global singleton master registry
uiux_registry = UIUXEngineeringRegistry()
