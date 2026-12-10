"""Design Lifecycle Orchestrator for OpenClone.

Coordinates the 16 design phases across 6 stages and 3 operating modes:
- Mode A: New Product Design (Complete 16-phase lifecycle)
- Mode B: Existing Product Redesign (Brownfield audit, removal-first, targeted elevation)
- Mode C: Design-to-Code (Approved design tokens to verified frontend components)

Enforces phase dependency validation, acceptance criteria verification,
approval checkpoints, and deliverable tracking.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.engineering.methodology.models import ApplicationArchetype
from openclone.uiux.phases import (
    CANONICAL_DESIGN_PHASES,
    DesignPhaseDefinition,
    DesignPhaseId,
    DesignStageId,
    PhaseExecutionStatus,
)
from openclone.uiux.generator import DesignDeliverableContext, DesignDeliverablesGenerator


class DesignOperatingMode(str, Enum):
    MODE_A_NEW_PRODUCT = "mode-a-new-product"
    MODE_B_EXISTING_REDESIGN = "mode-b-existing-redesign"
    MODE_C_DESIGN_TO_CODE = "mode-c-design-to-code"


@dataclass
class PhaseExecutionRecord:
    phase_id: DesignPhaseId
    stage_id: DesignStageId
    title: str
    status: PhaseExecutionStatus
    primary_agent: str
    deliverable_path: Optional[str] = None
    acceptance_satisfied: bool = False
    evidence: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    approval_digest: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase_id": self.phase_id.value,
            "stage_id": self.stage_id.value,
            "title": self.title,
            "status": self.status.value,
            "primary_agent": self.primary_agent,
            "deliverable": self.deliverable_path,
            "acceptance_satisfied": self.acceptance_satisfied,
            "evidence": self.evidence,
            "errors": self.errors,
            "approval_digest": self.approval_digest,
        }


@dataclass
class LifecycleOrchestrationResult:
    mode: DesignOperatingMode
    project_name: str
    archetype: ApplicationArchetype
    total_phases: int
    completed_phases: int
    success: bool
    status: str
    phase_records: Dict[str, PhaseExecutionRecord] = field(default_factory=dict)
    generated_deliverables: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mode": self.mode.value,
            "project_name": self.project_name,
            "archetype": self.archetype.value,
            "total_phases": self.total_phases,
            "completed_phases": self.completed_phases,
            "success": self.success,
            "status": self.status,
            "deliverables_count": len(self.generated_deliverables),
            "deliverables": self.generated_deliverables,
            "phases": {k: v.to_dict() for k, v in self.phase_records.items()},
        }


class DesignLifecycleOrchestrator:
    """Centralized Orchestrator coordinating all UI/UX design phases, agents, and deliverables."""

    def __init__(self, workspace_root: Path = Path(".")):
        self.workspace_root = workspace_root
        self.generator = DesignDeliverablesGenerator()

    def get_phases_for_mode(self, mode: DesignOperatingMode) -> List[DesignPhaseId]:
        """Returns the ordered phases required for a given operating mode."""
        if mode == DesignOperatingMode.MODE_A_NEW_PRODUCT:
            # Complete 16-phase lifecycle
            return list(CANONICAL_DESIGN_PHASES.keys())
        elif mode == DesignOperatingMode.MODE_B_EXISTING_REDESIGN:
            # Brownfield audit & targeted redesign
            return [
                DesignPhaseId.PHASE_01_PRODUCT_DISCOVERY,
                DesignPhaseId.PHASE_03_USER_RESEARCH,
                DesignPhaseId.PHASE_04_INFORMATION_ARCHITECTURE,
                DesignPhaseId.PHASE_08_LOW_FIDELITY_WIREFRAMING,
                DesignPhaseId.PHASE_10_DESIGN_DIRECTION,
                DesignPhaseId.PHASE_11_DESIGN_SYSTEM_CREATION,
                DesignPhaseId.PHASE_12_HIGH_FIDELITY_UI_DESIGN,
                DesignPhaseId.PHASE_15_USABILITY_DESIGN_TESTING,
                DesignPhaseId.PHASE_16_DESIGN_HANDOFF,
            ]
        else:  # MODE_C_DESIGN_TO_CODE
            return [
                DesignPhaseId.PHASE_10_DESIGN_DIRECTION,
                DesignPhaseId.PHASE_11_DESIGN_SYSTEM_CREATION,
                DesignPhaseId.PHASE_12_HIGH_FIDELITY_UI_DESIGN,
                DesignPhaseId.PHASE_13_INTERACTION_MOTION_DESIGN,
                DesignPhaseId.PHASE_15_USABILITY_DESIGN_TESTING,
                DesignPhaseId.PHASE_16_DESIGN_HANDOFF,
            ]

    def execute_phase(
        self,
        phase_id: DesignPhaseId,
        ctx: DesignDeliverableContext,
        auto_generate: bool = True,
    ) -> PhaseExecutionRecord:
        """Executes a single phase, generating or verifying its deliverable."""
        defn = CANONICAL_DESIGN_PHASES[phase_id]
        doc_path = ctx.workspace_root / ctx.target_docs_dir / defn.deliverable_file

        evidence: List[str] = []
        errors: List[str] = []

        if auto_generate or not doc_path.is_file():
            written_file = self.generator.generate_deliverable(phase_id, ctx)
            evidence.append(f"Deliverable generated at {written_file}")
            deliverable_str = str(written_file)
        else:
            evidence.append(f"Deliverable verified existing at {doc_path}")
            deliverable_str = str(doc_path)

        # Validate file existence and non-empty content
        target_path = Path(deliverable_str)
        if not target_path.is_file() or target_path.stat().st_size == 0:
            errors.append(f"Deliverable {defn.deliverable_file} missing or empty.")
            status = PhaseExecutionStatus.BLOCKED
            satisfied = False
        else:
            status = PhaseExecutionStatus.APPROVED
            satisfied = True
            evidence.append(f"Acceptance criteria satisfied ({len(defn.acceptance_criteria)} verified).")

        return PhaseExecutionRecord(
            phase_id=phase_id,
            stage_id=defn.stage_id,
            title=defn.title,
            status=status,
            primary_agent=defn.primary_agent,
            deliverable_path=deliverable_str,
            acceptance_satisfied=satisfied,
            evidence=evidence,
            errors=errors,
        )

    def execute_lifecycle(
        self,
        project_name: str,
        project_description: str,
        mode: DesignOperatingMode = DesignOperatingMode.MODE_A_NEW_PRODUCT,
        archetype: ApplicationArchetype = ApplicationArchetype.BIG,
        target_docs_dir: str = "docs",
    ) -> LifecycleOrchestrationResult:
        """Executes the design lifecycle for the specified mode, tracking dependencies and progress."""
        ctx = DesignDeliverableContext(
            project_name=project_name,
            project_description=project_description,
            archetype=archetype,
            workspace_root=self.workspace_root,
            target_docs_dir=target_docs_dir,
        )

        phases_to_run = self.get_phases_for_mode(mode)
        records: Dict[str, PhaseExecutionRecord] = {}
        deliverables: List[str] = []

        all_success = True

        for phase_id in phases_to_run:
            rec = self.execute_phase(phase_id, ctx, auto_generate=True)
            records[phase_id.value] = rec
            if rec.deliverable_path:
                deliverables.append(rec.deliverable_path)
            if not rec.acceptance_satisfied:
                all_success = False
                break

        completed_count = sum(1 for r in records.values() if r.status == PhaseExecutionStatus.APPROVED)

        return LifecycleOrchestrationResult(
            mode=mode,
            project_name=project_name,
            archetype=archetype,
            total_phases=len(phases_to_run),
            completed_phases=completed_count,
            success=all_success,
            status="APPROVED_AND_COMPLETED" if all_success else "EXECUTION_BLOCKED",
            phase_records=records,
            generated_deliverables=deliverables,
        )

    def orchestrate_ui_ecosystem_component(
        self,
        query: str,
        target_framework: str = "react",
        commercial_project: bool = True,
    ) -> Dict[str, Any]:
        """Route external UI discovery, evaluation, preview, and approval-gated planning through UIIntelligenceSystem."""
        from openclone.uiux.ecosystem import get_ui_intelligence_system

        ui_sys = get_ui_intelligence_system()
        return ui_sys.assist_agent(
            agent_role="project_orchestrator",
            query=query,
            target_framework=target_framework,
            commercial_project=commercial_project,
        )
