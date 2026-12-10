"""The 16 UI/UX Design Lifecycle Phases & 6 Stages of OpenClone.

Organizes the complete design lifecycle into six cohesive stages:
- Stage 01: Discovery & Research (Phases 01-03)
- Stage 02: UX Planning (Phases 04-06)
- Stage 03: Structural Design (Phases 07-09)
- Stage 04: Visual Design (Phases 10-13)
- Stage 05: Validation (Phases 14-15)
- Stage 06: Handoff (Phase 16)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class DesignStageId(str, Enum):
    STAGE_01_DISCOVERY_RESEARCH = "stage-01-discovery-research"
    STAGE_02_UX_PLANNING = "stage-02-ux-planning"
    STAGE_03_STRUCTURAL_DESIGN = "stage-03-structural-design"
    STAGE_04_VISUAL_DESIGN = "stage-04-visual-design"
    STAGE_05_VALIDATION = "stage-05-validation"
    STAGE_06_HANDOFF = "stage-06-handoff"


class DesignPhaseId(str, Enum):
    # Stage 01: Discovery & Research
    PHASE_01_PRODUCT_DISCOVERY = "phase-01-product-discovery"
    PHASE_02_REQUIREMENT_ANALYSIS = "phase-02-requirement-analysis"
    PHASE_03_USER_RESEARCH = "phase-03-user-research"

    # Stage 02: UX Planning
    PHASE_04_INFORMATION_ARCHITECTURE = "phase-04-information-architecture"
    PHASE_05_USER_PERSONA_JOURNEYS = "phase-05-user-persona-journeys"
    PHASE_06_USER_FLOW_DESIGN = "phase-06-user-flow-design"

    # Stage 03: Structural Design
    PHASE_07_CONTENT_STRATEGY = "phase-07-content-strategy"
    PHASE_08_LOW_FIDELITY_WIREFRAMING = "phase-08-low-fidelity-wireframing"
    PHASE_09_HIGH_FIDELITY_WIREFRAMING = "phase-09-high-fidelity-wireframing"

    # Stage 04: Visual Design
    PHASE_10_DESIGN_DIRECTION = "phase-10-design-direction"
    PHASE_11_DESIGN_SYSTEM_CREATION = "phase-11-design-system-creation"
    PHASE_12_HIGH_FIDELITY_UI_DESIGN = "phase-12-high-fidelity-ui-design"
    PHASE_13_INTERACTION_MOTION_DESIGN = "phase-13-interaction-motion-design"

    # Stage 05: Validation
    PHASE_14_INTERACTIVE_PROTOTYPING = "phase-14-interactive-prototyping"
    PHASE_15_USABILITY_DESIGN_TESTING = "phase-15-usability-design-testing"

    # Stage 06: Handoff
    PHASE_16_DESIGN_HANDOFF = "phase-16-design-handoff"


class PhaseExecutionStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    APPROVED = "APPROVED"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"


@dataclass
class DesignPhaseDefinition:
    """Canonical specification of a Design Lifecycle Phase."""
    phase_id: DesignPhaseId
    phase_number: int
    stage_id: DesignStageId
    title: str
    primary_agent: str
    lead_role: str
    deliverable_file: str
    responsibilities: List[str]
    input_artifacts: List[str]
    acceptance_criteria: List[str]
    skills: List[str]
    dependencies: List[DesignPhaseId] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase_id": self.phase_id.value,
            "phase_number": self.phase_number,
            "stage_id": self.stage_id.value,
            "title": self.title,
            "primary_agent": self.primary_agent,
            "lead_role": self.lead_role,
            "deliverable": self.deliverable_file,
            "responsibilities": self.responsibilities,
            "inputs": self.input_artifacts,
            "acceptance_criteria": self.acceptance_criteria,
            "skills": self.skills,
            "dependencies": [d.value for d in self.dependencies],
        }


CANONICAL_DESIGN_PHASES: Dict[DesignPhaseId, DesignPhaseDefinition] = {
    # Stage 01
    DesignPhaseId.PHASE_01_PRODUCT_DISCOVERY: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_01_PRODUCT_DISCOVERY,
        phase_number=1,
        stage_id=DesignStageId.STAGE_01_DISCOVERY_RESEARCH,
        title="Product Discovery",
        primary_agent="@agent:product-discovery-agent",
        lead_role="Product Discovery Lead",
        deliverable_file="PRODUCT_DESIGN_BRIEF.md",
        responsibilities=[
            "Clarify core product vision, mission statement, and strategic objectives.",
            "Identify user problems, target audiences, and market category.",
            "Benchmark competitor UX patterns and core differentiators.",
            "Establish product archetype (SaaS, Mobile, Developer Tool, AI Swarm).",
        ],
        input_artifacts=["Initial Concept / User Prompt"],
        acceptance_criteria=[
            "Target audience and market category explicitly defined.",
            "Primary problem statement formulated with observable user evidence.",
            "Competitor strengths and friction points documented.",
        ],
        skills=["product-discovery", "design-taste-frontend"],
        dependencies=[],
    ),
    DesignPhaseId.PHASE_02_REQUIREMENT_ANALYSIS: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_02_REQUIREMENT_ANALYSIS,
        phase_number=2,
        stage_id=DesignStageId.STAGE_01_DISCOVERY_RESEARCH,
        title="Requirement Analysis",
        primary_agent="@agent:requirements-engineer",
        lead_role="Requirements Engineer",
        deliverable_file="UI_UX_REQUIREMENTS.md",
        responsibilities=[
            "Specify functional and non-functional UI/UX requirements.",
            "Define user roles, permissions, and administrative boundaries.",
            "Prioritize features using MoSCoW matrix (Must, Should, Could, Won't).",
            "Document platform constraints (Browser targets, mobile viewports).",
        ],
        input_artifacts=["PRODUCT_DESIGN_BRIEF.md"],
        acceptance_criteria=[
            "All functional UI requirements mapped with priority levels.",
            "User roles and permission boundaries explicitly specified.",
            "Performance budgets (LCP < 1.5s, 60fps) documented.",
        ],
        skills=["requirements-engineering"],
        dependencies=[DesignPhaseId.PHASE_01_PRODUCT_DISCOVERY],
    ),
    DesignPhaseId.PHASE_03_USER_RESEARCH: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_03_USER_RESEARCH,
        phase_number=3,
        stage_id=DesignStageId.STAGE_01_DISCOVERY_RESEARCH,
        title="User Research",
        primary_agent="@agent:ux-researcher",
        lead_role="UX Researcher",
        deliverable_file="USER_RESEARCH_REPORT.md",
        responsibilities=[
            "Model user workflows, interview observations, and real-world behavioral habits.",
            "Identify acute friction points, hesitation triggers, and time sinks.",
            "Document accessibility accommodation requirements (WCAG 2.2 AA).",
        ],
        input_artifacts=["UI_UX_REQUIREMENTS.md"],
        acceptance_criteria=[
            "Jobs-To-Be-Done (JTBD) matrix mapped for each user tier.",
            "Pain points backed by observable workflow constraints.",
            "Accessibility baseline documented.",
        ],
        skills=["ux-pro"],
        dependencies=[DesignPhaseId.PHASE_02_REQUIREMENT_ANALYSIS],
    ),

    # Stage 02
    DesignPhaseId.PHASE_04_INFORMATION_ARCHITECTURE: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_04_INFORMATION_ARCHITECTURE,
        phase_number=4,
        stage_id=DesignStageId.STAGE_02_UX_PLANNING,
        title="Information Architecture",
        primary_agent="@agent:information-architect",
        lead_role="Information Architect",
        deliverable_file="INFORMATION_ARCHITECTURE.md",
        responsibilities=[
            "Construct application sitemap and hierarchical tree.",
            "Define global navigation (Sidebar, Topbar, Breadcrumbs).",
            "Establish content categorization and taxonomy.",
            "Eliminate dead ends and minimize navigation depth (<= 3 clicks).",
        ],
        input_artifacts=["USER_RESEARCH_REPORT.md"],
        acceptance_criteria=[
            "Complete sitemap with route paths and view states.",
            "Navigation drawer and menu hierarchy fully specified.",
            "Zero orphan views without navigation paths.",
        ],
        skills=["ux-pro"],
        dependencies=[DesignPhaseId.PHASE_03_USER_RESEARCH],
    ),
    DesignPhaseId.PHASE_05_USER_PERSONA_JOURNEYS: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_05_USER_PERSONA_JOURNEYS,
        phase_number=5,
        stage_id=DesignStageId.STAGE_02_UX_PLANNING,
        title="User Persona & Journey Mapping",
        primary_agent="@agent:user-journey-designer",
        lead_role="User Journey Designer",
        deliverable_file="USER_PERSONAS_AND_JOURNEYS.md",
        responsibilities=[
            "Formulate behavioral user personas (Operator, Administrator, Auditor).",
            "Map end-to-end user journeys across touchpoints.",
            "Highlight emotional highs, friction dips, and milestone aha moments.",
        ],
        input_artifacts=["INFORMATION_ARCHITECTURE.md"],
        acceptance_criteria=[
            "At least 2 concrete user personas with motivation and device habits.",
            "Complete step-by-step journey maps for primary conversion tasks.",
        ],
        skills=["ux-pro"],
        dependencies=[DesignPhaseId.PHASE_04_INFORMATION_ARCHITECTURE],
    ),
    DesignPhaseId.PHASE_06_USER_FLOW_DESIGN: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_06_USER_FLOW_DESIGN,
        phase_number=6,
        stage_id=DesignStageId.STAGE_02_UX_PLANNING,
        title="User Flow Design",
        primary_agent="@agent:user-flow-designer",
        lead_role="User Flow Designer",
        deliverable_file="USER_FLOW_SPECIFICATION.md",
        responsibilities=[
            "Map step-by-step task decision flows with branching logic.",
            "Design authentication flows (Login, MFA, SSO, Password Reset).",
            "Formulate comprehensive error recovery and empty-state recovery flows.",
        ],
        input_artifacts=["USER_PERSONAS_AND_JOURNEYS.md"],
        acceptance_criteria=[
            "All core tasks mapped as sequential decision trees.",
            "Error recovery path defined for every external dependency failure.",
            "Empty state onboarding action defined for first-time users.",
        ],
        skills=["ux-pro"],
        dependencies=[DesignPhaseId.PHASE_05_USER_PERSONA_JOURNEYS],
    ),

    # Stage 03
    DesignPhaseId.PHASE_07_CONTENT_STRATEGY: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_07_CONTENT_STRATEGY,
        phase_number=7,
        stage_id=DesignStageId.STAGE_03_STRUCTURAL_DESIGN,
        title="Content Strategy",
        primary_agent="@agent:content-strategist",
        lead_role="Content Strategist",
        deliverable_file="SCREEN_CONTENT_SPECIFICATION.md",
        responsibilities=[
            "Author concise, truthful, human-crafted interface copy.",
            "Define explicit button labels, instruction banners, and helper hints.",
            "Write compassionate, actionable error messages with recovery links.",
        ],
        input_artifacts=["USER_FLOW_SPECIFICATION.md"],
        acceptance_criteria=[
            "Zero placeholder text (lorem ipsum, buzzwords like 'Unleash Power').",
            "Actionable error copy with clear recovery guidance.",
            "Consistent terminology glossary established across all views.",
        ],
        skills=["ux-pro", "design-taste-frontend"],
        dependencies=[DesignPhaseId.PHASE_06_USER_FLOW_DESIGN],
    ),
    DesignPhaseId.PHASE_08_LOW_FIDELITY_WIREFRAMING: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_08_LOW_FIDELITY_WIREFRAMING,
        phase_number=8,
        stage_id=DesignStageId.STAGE_03_STRUCTURAL_DESIGN,
        title="Low-Fidelity Wireframing",
        primary_agent="@agent:wireframe-architect",
        lead_role="Wireframe Architect",
        deliverable_file="LOW_FIDELITY_WIREFRAMES.md",
        responsibilities=[
            "Block out macro screen layouts and section boundaries.",
            "Establish placement for navigation bars, headers, and main content feeds.",
            "Validate spatial relationships without visual styling distraction.",
        ],
        input_artifacts=["SCREEN_CONTENT_SPECIFICATION.md"],
        acceptance_criteria=[
            "Structural ASCII / Markdown wireframes for all primary views.",
            "One primary visual anchor per screen height (1440x900).",
            "Clear zoning between global navigation, content, and utilities.",
        ],
        skills=["ux-pro"],
        dependencies=[DesignPhaseId.PHASE_07_CONTENT_STRATEGY],
    ),
    DesignPhaseId.PHASE_09_HIGH_FIDELITY_WIREFRAMING: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_09_HIGH_FIDELITY_WIREFRAMING,
        phase_number=9,
        stage_id=DesignStageId.STAGE_03_STRUCTURAL_DESIGN,
        title="High-Fidelity Wireframing",
        primary_agent="@agent:wireframe-architect",
        lead_role="Senior Wireframe Architect",
        deliverable_file="HIGH_FIDELITY_WIREFRAMES.md",
        responsibilities=[
            "Define exact component dimensions and grid column spans.",
            "Specify container boundaries (Compact 448px, Dashboard 1280px).",
            "Document responsive restructuring across 1440, 1024, 768, and 390 viewports.",
        ],
        input_artifacts=["LOW_FIDELITY_WIREFRAMES.md"],
        acceptance_criteria=[
            "Exact component dimensions specified for desktop and mobile.",
            "Responsive layout transformation documented across 4 breakpoints.",
            "Zero ambiguous container overflow behaviors.",
        ],
        skills=["ux-pro", "responsive-engineering"],
        dependencies=[DesignPhaseId.PHASE_08_LOW_FIDELITY_WIREFRAMING],
    ),

    # Stage 04
    DesignPhaseId.PHASE_10_DESIGN_DIRECTION: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_10_DESIGN_DIRECTION,
        phase_number=10,
        stage_id=DesignStageId.STAGE_04_VISUAL_DESIGN,
        title="Design Direction",
        primary_agent="@agent:design-direction-specialist",
        lead_role="Design Direction Specialist",
        deliverable_file="VISUAL_DIRECTION.md",
        responsibilities=[
            "Curate visual references, moodboards, and aesthetic archetypes.",
            "Select design style (Modern SaaS, Bento Grid, Obsidian Luxury, Swiss Minimalist).",
            "Establish brand tone, visual balance, and surface depth philosophy.",
        ],
        input_artifacts=["HIGH_FIDELITY_WIREFRAMES.md", "PRODUCT_DESIGN_BRIEF.md"],
        acceptance_criteria=[
            "Clear aesthetic style choice defended by product domain evidence.",
            "Anti-AI-slop compliance: prohibition against purple gradient clichés.",
            "Moodboard and specular lighting rules defined.",
        ],
        skills=["design-taste-frontend", "design-system-engineering"],
        dependencies=[DesignPhaseId.PHASE_09_HIGH_FIDELITY_WIREFRAMING],
    ),
    DesignPhaseId.PHASE_11_DESIGN_SYSTEM_CREATION: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_11_DESIGN_SYSTEM_CREATION,
        phase_number=11,
        stage_id=DesignStageId.STAGE_04_VISUAL_DESIGN,
        title="Design System Creation",
        primary_agent="@agent:design-system-engineer",
        lead_role="Design Systems Engineer",
        deliverable_file="DESIGN_SYSTEM.md",
        responsibilities=[
            "Define multi-color tokens (HEX, RGB, HSL, OKLCH) with contrast ratios.",
            "Establish 18-token modular typography scale with negative tracking.",
            "Document 22-step spacing scale and exact dimension matrix.",
            "Implement light and dark mode CSS variables and Tailwind themes.",
        ],
        input_artifacts=["VISUAL_DIRECTION.md"],
        acceptance_criteria=[
            "Full color tokens across 50-950 scale steps with WCAG contrast verification.",
            "18 typography tokens specified with line heights and letter spacing.",
            "22-step spacing scale and button/input dimensions documented.",
            "Zero missing token values; theme modes supported.",
        ],
        skills=["design-system-engineering", "typography-standards"],
        dependencies=[DesignPhaseId.PHASE_10_DESIGN_DIRECTION],
    ),
    DesignPhaseId.PHASE_12_HIGH_FIDELITY_UI_DESIGN: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_12_HIGH_FIDELITY_UI_DESIGN,
        phase_number=12,
        stage_id=DesignStageId.STAGE_04_VISUAL_DESIGN,
        title="High-Fidelity UI Design",
        primary_agent="@agent:ui-designer",
        lead_role="Senior UI Designer",
        deliverable_file="HIGH_FIDELITY_UI_SPECIFICATION.md",
        responsibilities=[
            "Execute full visual designs with obsidian surfaces and top specular edge lights.",
            "Integrate authentic SVG iconography and genuine interface fragments.",
            "Verify visual hierarchy, equal content margins, and responsive layouts.",
        ],
        input_artifacts=["DESIGN_SYSTEM.md", "HIGH_FIDELITY_WIREFRAMES.md"],
        acceptance_criteria=[
            "All primary views specified with exact component classes and CSS variables.",
            "Equal left and right content margins across all screens.",
            "No empty image containers or unrendered placeholders.",
        ],
        skills=["design-taste-frontend", "design-system-engineering"],
        dependencies=[DesignPhaseId.PHASE_11_DESIGN_SYSTEM_CREATION],
    ),
    DesignPhaseId.PHASE_13_INTERACTION_MOTION_DESIGN: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_13_INTERACTION_MOTION_DESIGN,
        phase_number=13,
        stage_id=DesignStageId.STAGE_04_VISUAL_DESIGN,
        title="Interaction & Motion Design",
        primary_agent="@agent:motion-designer",
        lead_role="Interaction & Motion Designer",
        deliverable_file="INTERACTION_AND_MOTION_SPECIFICATION.md",
        responsibilities=[
            "Specify the 6-state matrix for all interactive elements.",
            "Define 1px tactile button depression on :active with instant release.",
            "Implement 60fps compositor springs (Snappy 400/30, Smooth 260/24).",
            "Mandate prefers-reduced-motion instant cut fallbacks.",
        ],
        input_artifacts=["HIGH_FIDELITY_UI_SPECIFICATION.md"],
        acceptance_criteria=[
            "6 discrete operational states defined for every interactive component.",
            "Compositor rule enforced: animation strictly on transform and opacity.",
            "prefers-reduced-motion fallback explicitly provided.",
        ],
        skills=["motion-design", "design-taste-frontend"],
        dependencies=[DesignPhaseId.PHASE_12_HIGH_FIDELITY_UI_DESIGN],
    ),

    # Stage 05
    DesignPhaseId.PHASE_14_INTERACTIVE_PROTOTYPING: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_14_INTERACTIVE_PROTOTYPING,
        phase_number=14,
        stage_id=DesignStageId.STAGE_05_VALIDATION,
        title="Interactive Prototyping",
        primary_agent="@agent:prototype-engineer",
        lead_role="Prototype Engineer",
        deliverable_file="INTERACTIVE_PROTOTYPE_SPECIFICATION.md",
        responsibilities=[
            "Model end-to-end user navigation flows and view transitions.",
            "Specify modal open/close choreography and Command Palette triggers (Cmd+K).",
            "Simulate asynchronous data mutation and streaming loading states.",
        ],
        input_artifacts=["INTERACTION_AND_MOTION_SPECIFICATION.md"],
        acceptance_criteria=[
            "Complete navigation state machine documented.",
            "Modal focus trapping and ESC key triggers specified.",
            "Skeleton screen transitions verified for CLS stability.",
        ],
        skills=["frontend-engineering", "motion-design"],
        dependencies=[DesignPhaseId.PHASE_13_INTERACTION_MOTION_DESIGN],
    ),
    DesignPhaseId.PHASE_15_USABILITY_DESIGN_TESTING: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_15_USABILITY_DESIGN_TESTING,
        phase_number=15,
        stage_id=DesignStageId.STAGE_05_VALIDATION,
        title="Usability & Design Testing",
        primary_agent="@agent:usability-tester",
        lead_role="Usability & Quality Engineer",
        deliverable_file="DESIGN_VALIDATION_REPORT.md",
        responsibilities=[
            "Conduct cognitive walkthroughs of primary task flows.",
            "Verify WCAG 2.2 contrast ratios (>= 4.5:1 text, >= 3:1 controls).",
            "Audit touch targets (>= 48px) and multi-breakpoint responsive stability.",
            "Enforce Taste Skill finish gate compliance (GATE: PASS).",
        ],
        input_artifacts=["INTERACTIVE_PROTOTYPE_SPECIFICATION.md"],
        acceptance_criteria=[
            "Zero high-friction usability blockers on core conversion flows.",
            "100% pass on WCAG 2.2 AA contrast and keyboard focus-visible tests.",
            "Responsive layout tested at 1440, 1024, 768, and 390 with zero horizontal overflow.",
        ],
        skills=["accessibility-engineering", "testing-verification", "design-taste-frontend"],
        dependencies=[DesignPhaseId.PHASE_14_INTERACTIVE_PROTOTYPING],
    ),

    # Stage 06
    DesignPhaseId.PHASE_16_DESIGN_HANDOFF: DesignPhaseDefinition(
        phase_id=DesignPhaseId.PHASE_16_DESIGN_HANDOFF,
        phase_number=16,
        stage_id=DesignStageId.STAGE_06_HANDOFF,
        title="Design Documentation & Handoff",
        primary_agent="@agent:design-handoff-specialist",
        lead_role="Design Systems & Handoff Lead",
        deliverable_file="DESIGN_HANDOFF_PACKAGE.md",
        responsibilities=[
            "Compile production-ready design specifications for engineering teams.",
            "Export CSS custom properties, Tailwind theme configs, and component props.",
            "Provide developer implementation checklists and visual QA scorecards.",
        ],
        input_artifacts=["DESIGN_VALIDATION_REPORT.md", "DESIGN_SYSTEM.md"],
        acceptance_criteria=[
            "Complete handoff package ready for Frontend Engineering.",
            "All design tokens compiled into code-ready assets.",
            "Explicit acceptance criteria for developer verification provided.",
        ],
        skills=["frontend-engineering", "design-system-engineering"],
        dependencies=[DesignPhaseId.PHASE_15_USABILITY_DESIGN_TESTING],
    ),
}
