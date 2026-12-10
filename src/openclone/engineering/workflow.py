"""Unified 18-Stage Engineering Workflow Engine tying all registries, routing, collaboration, harness, and loop together."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.autonomous.models import ExecutionMode
from src.openclone.engineering.collaboration import EngineeringCollaborationEngine, HandoffStatus
from src.openclone.engineering.gap_analysis import EngineeringGapAnalyzer
from src.openclone.engineering.task_routing import EngineeringTaskRouter
from src.openclone.engineering.validation import EngineeringCapabilityValidator
from src.openclone.harness.engine import HarnessEngine
from src.openclone.loop.repair_executor import RepairStrategyFn


WORKFLOW_STAGES = [
    "USER_REQUIREMENT",
    "PROJECT_INTELLIGENCE",
    "REQUIREMENT_ANALYSIS",
    "ENGINEERING_CLASSIFICATION",
    "DEPARTMENT_IDENTIFICATION",
    "ROLE_IDENTIFICATION",
    "SKILL_IDENTIFICATION",
    "TECHNOLOGY_SELECTION",
    "TOOL_VALIDATION",
    "AGENT_CAPABILITY_VALIDATION",
    "TASK_ROUTING",
    "COLLABORATION_PLANNING",
    "EXECUTION_PLAN",
    "HUMAN_APPROVAL",
    "AUTONOMOUS_EXECUTION",
    "TESTING",
    "INDEPENDENT_VERIFICATION",
    "DELIVERY",
]


class UnifiedEngineeringWorkflowEngine:
    """Configures and runs end-to-end engineering intelligence workflows across all OpenClone subsystems."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.router = EngineeringTaskRouter()
        self.validator = EngineeringCapabilityValidator(
            role_reg=self.router.role_reg,
            skill_reg=self.router.skill_reg,
            tech_reg=self.router.tech_reg,
            tool_reg=self.router.tool_reg,
            agent_reg=self.router.agent_reg,
        )
        self.collaborator = EngineeringCollaborationEngine()
        self.gap_analyzer = EngineeringGapAnalyzer(self.validator)

    def execute_workflow(
        self,
        requirement: str,
        complexity_override: Optional[str] = None,
        verify_command: Optional[List[str]] = None,
        repair_strategy: Optional[RepairStrategyFn] = None,
        approved: bool = False,
        execute_harness: bool = True,
    ) -> Dict[str, Any]:
        routing = self.router.route_task(requirement)
        validation = self.validator.validate_routing_plan(routing)
        gaps = self.gap_analyzer.analyze_gaps(self.workspace_root, routing, validation)
        handoffs = self.collaborator.plan_handoffs(routing)

        if routing.needs_clarification:
            return {
                "status": "NEEDS_CLARIFICATION",
                "stages_executed": WORKFLOW_STAGES[:11],
                "routing": routing.to_dict(),
                "validation": validation.to_dict(),
                "gap_analysis": gaps,
                "collaboration_handoffs": [h.to_dict() for h in handoffs],
                "message": "Low confidence task assignment; clarification required prior to execution.",
            }

        if not validation.valid and not approved:
            return {
                "status": "BLOCKED_CAPABILITY_GAP",
                "stages_executed": WORKFLOW_STAGES[:12],
                "routing": routing.to_dict(),
                "validation": validation.to_dict(),
                "gap_analysis": gaps,
                "collaboration_handoffs": [h.to_dict() for h in handoffs],
                "message": "Required capability/tool/role validation detected missing dependencies.",
            }

        loop_report_dict: Optional[Dict[str, Any]] = None
        quality_summary: Optional[Dict[str, Any]] = None
        final_status = "PLANNED"

        if execute_harness:
            mode = ExecutionMode.STANDARD if (complexity_override or routing.complexity) != "LOW" else ExecutionMode.FAST
            harness = HarnessEngine(workspace_root=self.workspace_root, mode=mode)
            loop_res, exec_report = harness.run_controlled_loop(
                task_id="ei-workflow",
                agent_id=routing.selected_agents[0] if routing.selected_agents else "agent-backend-architect",
                skill_id=routing.required_skills[0] if routing.required_skills else None,
                verify_command=verify_command,
                repair_strategy=repair_strategy,
                approved=approved,
            )
            loop_report_dict = loop_res.to_dict()

            # Advance handoff contracts based on real loop outcome
            for h in handoffs:
                target_status = HandoffStatus.COMPLETED if loop_res.succeeded else HandoffStatus.BLOCKED
                self.collaborator.transition_handoff(h.contract_id, target_status, notes=loop_res.final_status.value)

            last_verif = loop_res.verification_results[-1] if loop_res.verification_results else {}
            v_total = int(last_verif.get("executed_count", 0)) or 1
            v_pass = int(last_verif.get("passed_count", 0)) if loop_res.succeeded else 0
            v_fail = 0 if loop_res.succeeded else max(1, v_total - v_pass)
            q_rep = harness.evaluate_quality_gate(
                set_d_blueprint={
                    "feature_catalogue": [{"id": "FEAT-EI", "name": requirement[:60]}],
                    "solutions": [{"id": "SOL-EI", "name": routing.task_category}],
                    "traceability_matrix": [{"feature": "FEAT-EI", "verified": loop_res.succeeded}],
                },
                tasks=[
                    {"task_id": "PHASE-01-START", "title": "Routing & Validation"},
                    {"task_id": "PHASE-01-COMPLETION", "title": "Verification & Delivery"},
                ],
                test_results={"total": v_total, "passed": v_pass, "failed": v_fail},
            )
            quality_summary = {"overall_score": q_rep.overall_score, "release_verdict": q_rep.release_verdict}
            final_status = loop_res.final_status.value

        return {
            "status": final_status,
            "stages_executed": WORKFLOW_STAGES,
            "routing": routing.to_dict(),
            "validation": validation.to_dict(),
            "gap_analysis": gaps,
            "collaboration_handoffs": [h.to_dict() for h in handoffs],
            "loop_report": loop_report_dict,
            "quality_evaluation": quality_summary,
        }
