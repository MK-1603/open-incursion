"""Core Intelligence Integration Hub connecting Agents, Skills, Domains, Prompts, Workflows, and Diagnostics."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.engineering.service import EngineeringIntelligenceService
from src.openclone.intelligence.agent_registry import AgentRegistry
from src.openclone.intelligence.prompt_engine import (
    PromptBuilder,
    PromptExecutionEngine,
    PromptRegistry,
)
from src.openclone.terminal.backend import TerminalBackend


class IntelligenceHub:
    """Unified, non-circular facade connecting OpenClone's core intelligence subsystems."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.agent_registry = AgentRegistry()
        self.engineering = EngineeringIntelligenceService(workspace_root=self.workspace_root)
        self.prompt_registry = PromptRegistry()
        self.prompt_builder = PromptBuilder(
            registry=self.prompt_registry,
            workspace_root=self.workspace_root,
        )
        self.prompt_executor = PromptExecutionEngine(registry=self.prompt_registry)
        self.backend = TerminalBackend(self.workspace_root)
        self._execution_history: List[Dict[str, Any]] = []

    def discover_agent_skills(self, agent_id: str) -> Dict[str, Any]:
        agent = self.agent_registry.get(agent_id)
        if not agent:
            return {"found": False, "agent_id": agent_id, "skills": []}
        all_skills = {s.get("id"): s for s in self.engineering.discover_skills()}
        skills_dir = self.workspace_root / "skills"
        disk_skills = {p.parent.name for p in skills_dir.glob("*/SKILL.md")} if skills_dir.is_dir() else set()
        resolved = []
        for sk in agent.primary_skills + agent.secondary_skills:
            resolved.append(
                {
                    "skill": sk,
                    "registered": sk in all_skills,
                    "has_skill_md": sk in disk_skills,
                }
            )
        return {"found": True, "agent_id": agent_id, "skills": resolved}

    def recommend_for_domain(self, task_description: str) -> Dict[str, Any]:
        routing = self.engineering.classify_and_route(task_description)
        return {
            "task": task_description,
            "primary_roles": routing.get("primary_roles", []),
            "selected_agents": routing.get("selected_agents", []),
            "required_skills": routing.get("required_skills", []),
            "confidence": routing.get("confidence", 0.0),
        }

    def execute_task(
        self,
        objective: str,
        *,
        domain: str = "engineering",
        task_category: str = "architecture",
        context: str = "",
    ) -> Dict[str, Any]:
        try:
            built = self.prompt_builder.build(
                objective=objective,
                domain=domain,
                task_category=task_category,
                context=context or f"Workspace: {self.workspace_root}",
            )
            exec_res = self.prompt_executor.execute(built["rendered_prompt"])
            record = {
                "ok": exec_res["status"] == "completed",
                "routed": built["routed_intelligence"],
                "prompt_id": built["template"].prompt_id,
                "execution": exec_res,
            }
            self._execution_history.append(record)
            return record
        except Exception as exc:
            classified = self.backend.classify_error(str(exc))
            failure = {
                "ok": False,
                "error": str(exc),
                "classification": classified,
            }
            self._execution_history.append(failure)
            return failure

    def get_execution_history(self) -> List[Dict[str, Any]]:
        return list(self._execution_history)
