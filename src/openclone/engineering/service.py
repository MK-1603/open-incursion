"""Unified Engineering Intelligence Service API exposing discovery, routing, collaboration, validation, and persistence."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.engineering.assessment import ProjectAssessmentEngine
from src.openclone.engineering.evolution import RegistryEvolutionManager
from src.openclone.engineering.gap_analysis import EngineeringGapAnalyzer
from src.openclone.engineering.graph import KnowledgeGraphEngine
from src.openclone.engineering.persistence import EngineeringIntelligenceStore
from src.openclone.engineering.workflow import UnifiedEngineeringWorkflowEngine


class EngineeringIntelligenceService:
    """Single typed interface for Master Orchestrator, CLI, MCP, and platform services."""

    def __init__(self, workspace_root: Optional[Path] = None, db_path: Optional[Path] = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.workflow = UnifiedEngineeringWorkflowEngine(self.workspace_root)
        self.router = self.workflow.router
        self.validator = self.workflow.validator
        self.collaborator = self.workflow.collaborator
        self.gap_analyzer = self.workflow.gap_analyzer
        self.evolution = RegistryEvolutionManager(
            role_reg=self.router.role_reg,
            skill_reg=self.router.skill_reg,
            tech_reg=self.router.tech_reg,
            tool_reg=self.router.tool_reg,
        )
        self.db_path = db_path or (self.workspace_root / ".openclone" / "engineering_intelligence.db")

    def discover_departments(self, query: Optional[str] = None) -> List[Dict[str, Any]]:
        depts = self.router.dept_reg.classify(query) if query else self.router.dept_reg.list_all()
        return [d.to_dict() for d in depts]

    def discover_roles(self, department_id: Optional[str] = None, skill: Optional[str] = None, technology: Optional[str] = None) -> List[Dict[str, Any]]:
        if skill or technology:
            roles = self.router.role_reg.filter_roles(skill=skill, technology=technology)
            if department_id:
                roles = [r for r in roles if r.department_id == department_id]
        else:
            roles = self.router.role_reg.list_roles(department_id=department_id)
        return [r.to_dict() for r in roles]

    def discover_skills(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        return [s.to_dict() for s in self.router.skill_reg.list_skills(category=category)]

    def discover_technologies(self, name: Optional[str] = None) -> List[Dict[str, Any]]:
        if name:
            found = self.router.tech_reg.find_by_name(name)
            return [found.to_dict()] if found else []
        return [t.to_dict() for t in self.router.tech_reg.list_technologies()]

    def discover_tools(self, role_id: Optional[str] = None) -> List[Dict[str, Any]]:
        tools = self.router.tool_reg.find_by_role(role_id) if role_id else self.router.tool_reg.list_all()
        return [t.to_dict() for t in tools]

    def discover_agents(self, role_id: Optional[str] = None) -> List[Dict[str, Any]]:
        agents = self.router.agent_reg.find_agents_for_role(role_id) if role_id else self.router.agent_reg.list_all()
        return [
            {
                "id": a.id,
                "name": a.name,
                "department": a.department,
                "tier": a.tier.value,
                "supported_roles": a.supported_roles,
                "primary_skills": a.primary_skills,
                "allowed_tools": a.allowed_tools,
            }
            for a in agents
        ]

    def classify_and_route(self, task_description: str) -> Dict[str, Any]:
        return self.router.route_task(task_description).to_dict()

    def recommend_roles(self, task_description: str) -> Dict[str, Any]:
        res = self.router.route_task(task_description)
        return {
            "primary_roles": res.primary_roles,
            "supporting_roles": res.supporting_roles,
            "verification_roles": res.verification_roles,
            "confidence": res.confidence,
            "needs_clarification": res.needs_clarification,
        }

    def select_agents(self, task_description: str) -> Dict[str, Any]:
        res = self.router.route_task(task_description)
        return {"selected_agents": res.selected_agents, "role_agent_map": res.role_agent_map}

    def plan_collaboration(self, task_description: str) -> List[Dict[str, Any]]:
        res = self.router.route_task(task_description)
        return [c.to_dict() for c in self.collaborator.plan_handoffs(res)]

    def validate_capabilities(self, task_description: str) -> Dict[str, Any]:
        res = self.router.route_task(task_description)
        return self.validator.validate_routing_plan(res).to_dict()

    def analyze_gaps(self, task_description: str) -> Dict[str, Any]:
        res = self.router.route_task(task_description)
        return self.gap_analyzer.analyze_gaps(self.workspace_root, res)

    def assess_project(self, target_repo: Optional[Path] = None, project_name: str = "TargetProject") -> Dict[str, Any]:
        return ProjectAssessmentEngine.assess_repository(target_repo or self.workspace_root, project_name=project_name)

    def persist_ecosystem(self) -> Dict[str, int]:
        """Seed relational SQLite database from live registries and Knowledge Graph."""
        store = EngineeringIntelligenceStore(self.db_path)
        try:
            return store.seed_snapshot(
                departments=[d.to_dict() for d in self.router.dept_reg.list_all()],
                roles=[r.to_dict() for r in self.router.role_reg.list_roles()],
                skills=[s.to_dict() for s in self.router.skill_reg.list_skills()],
                technologies=[t.to_dict() for t in self.router.tech_reg.list_technologies()],
                tools=[t.to_dict() for t in self.router.tool_reg.list_all()],
                agents=self.discover_agents(),
                edges=self.router.graph.export_edges(),
            )
        finally:
            store.close()
