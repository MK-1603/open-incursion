"""Standardized UI/UX Engineering Workflows for OpenClone (v2.0).

Implements the three canonical operational workflows:
- Workflow A: New Product Design (Greenfield Discovery to Visual QA)
- Workflow B: Existing Application Improvement (Brownfield Audit to Controlled Remediation)
- Workflow C: Design-to-Code (Token & Component Mapping to Verified Implementation)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from openclone.uiux.domains import UIUXDomainId


class UIUXWorkflowType(str, Enum):
    NEW_PRODUCT_DESIGN = "workflow-a-new-product"
    EXISTING_APP_IMPROVEMENT = "workflow-b-existing-app"
    DESIGN_TO_CODE = "workflow-c-design-to-code"


@dataclass
class WorkflowStep:
    step_number: int
    name: str
    governing_domain: UIUXDomainId
    primary_role: str
    action_description: str
    gate_condition: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step": self.step_number,
            "name": self.name,
            "domain": self.governing_domain.value,
            "role": self.primary_role,
            "action": self.action_description,
            "gate": self.gate_condition,
        }


@dataclass
class UIUXWorkflow:
    workflow_id: UIUXWorkflowType
    title: str
    description: str
    steps: List[WorkflowStep] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workflow_id": self.workflow_id.value,
            "title": self.title,
            "description": self.description,
            "steps": [s.to_dict() for s in self.steps],
        }


WORKFLOW_A_NEW_PRODUCT = UIUXWorkflow(
    workflow_id=UIUXWorkflowType.NEW_PRODUCT_DESIGN,
    title="Workflow A: New Product Design",
    description="End-to-end design engineering lifecycle for greenfield projects.",
    steps=[
        WorkflowStep(1, "Requirement Analysis", UIUXDomainId.D01_DESIGN_STRATEGY, "Principal UI/UX Architect", "Establish product archetype, user problem, and core constraints.", "Approved docs/PRD.md"),
        WorkflowStep(2, "UX Research & JTBD", UIUXDomainId.D02_UX_RESEARCH, "UX Researcher", "Define personas, jobs-to-be-done, and context constraints.", "Research matrix verified"),
        WorkflowStep(3, "Information Architecture", UIUXDomainId.D03_INFORMATION_ARCHITECTURE, "Information Architect", "Construct site map, navigation hierarchies, and content taxonomy.", "Sitemap approved"),
        WorkflowStep(4, "User Flows & Decision Trees", UIUXDomainId.D04_USER_JOURNEY_FLOW, "User Flow Designer", "Map critical user task flows and recovery paths.", "All recovery paths mapped"),
        WorkflowStep(5, "Structural Wireframes", UIUXDomainId.D06_WIREFRAME_ENGINEERING, "Wireframe Architect", "Produce layout zoning at 1440, 1024, and 390 viewports.", "Layout blueprints validated"),
        WorkflowStep(6, "Design System Setup", UIUXDomainId.D08_DESIGN_SYSTEM_ENGINEERING, "Design Systems Engineer", "Establish tokens, typography scale, and color palettes.", "docs/DESIGN.md generated"),
        WorkflowStep(7, "High-Fidelity UI Design", UIUXDomainId.D07_VISUAL_DESIGN, "UI Designer", "Apply obsidian surfaces, top specular highlights, and authentic data displays.", "Visual specs ready"),
        WorkflowStep(8, "Design Review Gate", UIUXDomainId.D18_DESIGN_VALIDATION, "Visual QA Engineer", "Execute Taste Skill pre-build gate verification.", "GATE: READY achieved"),
        WorkflowStep(9, "Component Implementation", UIUXDomainId.D11_COMPONENT_ENGINEERING, "Design-to-Code Engineer", "Generate production React/Vue/HTML components with 6-state matrix.", "Unit tests pass"),
        WorkflowStep(10, "Visual & Accessibility QA", UIUXDomainId.D14_ACCESSIBILITY_ENGINEERING, "Accessibility Auditor", "Verify WCAG 2.2 contrast (>= 4.5:1), keyboard focus, and 60fps compositor.", "GATE: PASS achieved"),
    ],
)

WORKFLOW_B_EXISTING_APP = UIUXWorkflow(
    workflow_id=UIUXWorkflowType.EXISTING_APP_IMPROVEMENT,
    title="Workflow B: Existing Application Improvement",
    description="Controlled brownfield inspection, removal of AI slop, and systematic visual elevation.",
    steps=[
        WorkflowStep(1, "Repository & Token Inspection", UIUXDomainId.D01_DESIGN_STRATEGY, "Principal UI/UX Architect", "Discover existing AGENTS.md, CSS tokens, and Tailwind configuration.", "Project constraints logged"),
        WorkflowStep(2, "Anti-AI-Slop & Contrast Audit", UIUXDomainId.D18_DESIGN_VALIDATION, "Visual QA Engineer", "Run audit-slop.mjs and color contrast evaluations on source files.", "Audit findings cataloged"),
        WorkflowStep(3, "Removal-First Plan", UIUXDomainId.D04_USER_JOURNEY_FLOW, "UX Architect", "Categorize items into PRESERVE, MODIFY, REMOVE, ADD (Janitor Rule).", "Removal plan signed off"),
        WorkflowStep(4, "Controlled Token Alignment", UIUXDomainId.D08_DESIGN_SYSTEM_ENGINEERING, "Design Systems Engineer", "Harmonize spacing, typography scale, and surface elevation to canonical tokens.", "Tokens synchronized"),
        WorkflowStep(5, "Regression & Visual Finish", UIUXDomainId.D18_DESIGN_VALIDATION, "Visual QA Engineer", "Test layout stability across viewports; verify no dropped frames.", "Regression test pass"),
    ],
)

WORKFLOW_C_DESIGN_TO_CODE = UIUXWorkflow(
    workflow_id=UIUXWorkflowType.DESIGN_TO_CODE,
    title="Workflow C: Design-to-Code Engineering",
    description="High-fidelity translation of specifications into accessible, high-performance UI components.",
    steps=[
        WorkflowStep(1, "Specification Ingestion", UIUXDomainId.D07_VISUAL_DESIGN, "Design-to-Code Engineer", "Ingest component requirements from docs/DESIGN.md.", "Spec validated"),
        WorkflowStep(2, "Token & Prop Binding", UIUXDomainId.D11_COMPONENT_ENGINEERING, "Component Architect", "Map colors, typography, dimensions, and spacing to CSS variables.", "Zero hardcoded hex values"),
        WorkflowStep(3, "Interaction State Engineering", UIUXDomainId.D12_INTERACTION_MOTION, "Interaction Designer", "Implement default, hover, active (1px depression), focus, disabled, loading.", "6 states implemented"),
        WorkflowStep(4, "Motion & Spring Integration", UIUXDomainId.D12_INTERACTION_MOTION, "Motion Designer", "Apply 60fps compositor physics and prefers-reduced-motion fallback.", "Compositor audit green"),
        WorkflowStep(5, "Responsive & Accessibility Verification", UIUXDomainId.D14_ACCESSIBILITY_ENGINEERING, "Accessibility Auditor", "Verify 48px touch targets and full keyboard tab-walk coverage.", "All verification gates passed"),
    ],
)

CANONICAL_UIUX_WORKFLOWS: Dict[UIUXWorkflowType, UIUXWorkflow] = {
    UIUXWorkflowType.NEW_PRODUCT_DESIGN: WORKFLOW_A_NEW_PRODUCT,
    UIUXWorkflowType.EXISTING_APP_IMPROVEMENT: WORKFLOW_B_EXISTING_APP,
    UIUXWorkflowType.DESIGN_TO_CODE: WORKFLOW_C_DESIGN_TO_CODE,
}
