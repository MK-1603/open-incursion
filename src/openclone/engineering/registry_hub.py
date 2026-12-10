"""Unified RegistryHub connecting all 13 OpenClone registries with stable contracts and versioning."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.core.modules import ModuleManager
from src.openclone.engineering.ecosystem_registry import EngineeringRegistry
from src.openclone.engineering.mk_framework import MKFrameworkBridge
from src.openclone.engineering.skills import EngineeringSkillRegistry
from src.openclone.intelligence.agent_registry import AgentRegistry
from src.openclone.intelligence.prompt_engine import PromptRegistry
from src.openclone.intelligence.tool_registry import ToolRegistry
from src.openclone.mcp.server import TOOLS as MCP_TOOLS
from src.openclone.mlops.engine import ModelRegistry
from src.openclone.quality.evaluator import QualityEvaluator


class DatasetRegistry:
    def __init__(self) -> None:
        self._datasets: Dict[str, Dict[str, Any]] = {}

    def register(self, dataset_id: str, schema: Dict[str, Any], version: str = "1.0.0") -> None:
        self._datasets[dataset_id] = {"dataset_id": dataset_id, "schema": schema, "version": version}

    def list_all(self) -> List[Dict[str, Any]]:
        return list(self._datasets.values())


class ExperimentRegistry:
    def __init__(self) -> None:
        self._experiments: Dict[str, Dict[str, Any]] = {}

    def register(self, experiment_id: str, metadata: Dict[str, Any], version: str = "1.0.0") -> None:
        self._experiments[experiment_id] = {"experiment_id": experiment_id, "metadata": metadata, "version": version}

    def list_all(self) -> List[Dict[str, Any]]:
        return list(self._experiments.values())


class RegistryHub:
    """Single interconnected hub uniting all 13 OpenClone registries."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        self.engineering = EngineeringRegistry()
        self.agents = AgentRegistry()
        self.skills = EngineeringSkillRegistry()
        self.tools = ToolRegistry()
        self.plugins = ModuleManager(self.workspace_root)
        self.mcp_tools = list(MCP_TOOLS)
        self.prompts = PromptRegistry()
        self.mk_framework = MKFrameworkBridge(self.workspace_root, registry=self.engineering)
        self.workflows = self.mk_framework.list_workflows()
        self.evaluation = QualityEvaluator()
        self.models = ModelRegistry()
        self.datasets = DatasetRegistry()
        self.experiments = ExperimentRegistry()

    def summary(self) -> Dict[str, Any]:
        return {
            "departments": len(self.engineering.list_all()),
            "agents": len(self.agents.list_all()),
            "skills": len(self.skills.list_skills()),
            "tools": len(self.tools.list_all()),
            "modules_plugins": len(self.plugins.modules),
            "mcp_tools": len(self.mcp_tools),
            "prompts": len(self.prompts.list_all()),
            "workflows": len(self.workflows),
            "models": len(self.models.list_models()),
            "datasets": len(self.datasets.list_all()),
            "experiments": len(self.experiments.list_all()),
        }
