"""Master 21-Stage Engineering Workflow Orchestrator supporting Agile and Waterfall modes."""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


MASTER_STAGES: List[Dict[str, Any]] = [
    {"id": 1, "name": "Idea intake", "agent": "agent-project-intelligence-architect", "approval_required": False},
    {"id": 2, "name": "Project analysis", "agent": "agent-reverse-engineer", "approval_required": False},
    {"id": 3, "name": "AI research", "agent": "agent-project-intelligence-architect", "approval_required": False},
    {"id": 4, "name": "Requirements definition", "agent": "agent-project-intelligence-architect", "approval_required": False},
    {"id": 5, "name": "Product specification", "agent": "agent-project-intelligence-architect", "approval_required": False},
    {"id": 6, "name": "Architecture design", "agent": "agent-backend-architect", "approval_required": False},
    {"id": 7, "name": "Database design", "agent": "agent-backend-architect", "approval_required": False},
    {"id": 8, "name": "UX/UI design", "agent": "agent-uiux-auditor", "approval_required": False},
    {"id": 9, "name": "Design approval", "agent": "agent-uiux-auditor", "approval_required": True},
    {"id": 10, "name": "Implementation planning", "agent": "agent-project-intelligence-architect", "approval_required": False},
    {"id": 11, "name": "Agent assignment", "agent": "agent-project-intelligence-architect", "approval_required": False},
    {"id": 12, "name": "Development", "agent": "agent-frontend-craftsman", "approval_required": False},
    {"id": 13, "name": "Testing", "agent": "agent-independent-verifier", "approval_required": False},
    {"id": 14, "name": "Debugging", "agent": "agent-independent-verifier", "approval_required": False},
    {"id": 15, "name": "Independent verification", "agent": "agent-independent-verifier", "approval_required": False},
    {"id": 16, "name": "Git integration", "agent": "git-agent", "approval_required": True},
    {"id": 17, "name": "Preview deployment", "agent": "git-agent", "approval_required": False},
    {"id": 18, "name": "Production approval", "agent": "agent-independent-verifier", "approval_required": True},
    {"id": 19, "name": "Production deployment", "agent": "git-agent", "approval_required": True},
    {"id": 20, "name": "Monitoring", "agent": "agent-independent-verifier", "approval_required": False},
    {"id": 21, "name": "Release documentation", "agent": "agent-technical-writer", "approval_required": False},
]


@dataclass
class WorkflowStageRecord:
    stage_id: int
    name: str
    agent: str
    status: str
    approval_required: bool
    timestamp: float = field(default_factory=time.time)
    detail: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class MasterWorkflowOrchestrator:
    """Coordinates the 21-stage lifecycle in Agile (iterative) or Waterfall (milestone) mode."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.history: List[Dict[str, Any]] = []

    def plan(self, goal: str, methodology: str = "agile") -> Dict[str, Any]:
        mode = methodology.strip().lower()
        if mode not in ("agile", "waterfall"):
            raise ValueError("methodology must be 'agile' or 'waterfall'")
        stages = [
            {
                **s,
                "dependencies": [s["id"] - 1] if (mode == "waterfall" and s["id"] > 1) else [],
                "validation_gate": "required" if s["approval_required"] else "automated",
            }
            for s in MASTER_STAGES
        ]
        return {"goal": goal, "methodology": mode, "stage_count": len(stages), "stages": stages}

    def execute_stage(
        self,
        stage_id: int,
        *,
        approved: bool = False,
        detail: str = "",
    ) -> WorkflowStageRecord:
        spec = next((s for s in MASTER_STAGES if s["id"] == stage_id), None)
        if not spec:
            raise ValueError(f"Unknown stage_id: {stage_id}")
        if spec["approval_required"] and not approved:
            rec = WorkflowStageRecord(
                stage_id=stage_id,
                name=spec["name"],
                agent=spec["agent"],
                status="BLOCKED_APPROVAL_REQUIRED",
                approval_required=True,
                detail="Human approval required before proceeding.",
            )
            self.history.append(rec.to_dict())
            return rec
        rec = WorkflowStageRecord(
            stage_id=stage_id,
            name=spec["name"],
            agent=spec["agent"],
            status="COMPLETED",
            approval_required=spec["approval_required"],
            detail=detail or f"Executed stage '{spec['name']}'",
        )
        self.history.append(rec.to_dict())
        return rec
