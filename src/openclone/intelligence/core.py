"""Universal Engineering Intelligence Core for OpenClone.

Coordinates SkillRegistry, ToolRegistry, AgentRegistry, IntegrationRegistry,
and CapabilityDiscoveryEngine into a unified intelligence ecosystem.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from .skill_registry import SkillRegistry, SkillDescriptor
from .tool_registry import ToolRegistry, ToolDescriptor
from .agent_registry import AgentRegistry, AgentDescriptor
from .integration_registry import IntegrationRegistry, IntegrationDescriptor
from .capability_discovery import CapabilityDiscoveryEngine, CapabilityDiscoveryPlan
from .integrations_bridge import IntegrationWorkflowOrchestrator
from openclone.uiux.ecosystem import UIIntelligenceSystem, get_ui_intelligence_system


class EngineeringIntelligenceCore:
    """The central intelligence layer responsible for discovering, registering,

    selecting, and orchestrating all engineering capabilities.
    """

    def __init__(self, root_dir: Optional[Path] = None):
        self.root_dir = root_dir or Path(__file__).resolve().parents[3]
        self.skills = SkillRegistry(self.root_dir)
        self.tools = ToolRegistry()
        self.agents = AgentRegistry()
        self.integrations = IntegrationRegistry()
        self.ui_intelligence: UIIntelligenceSystem = get_ui_intelligence_system()
        self.integration_orchestrator = IntegrationWorkflowOrchestrator()
        self.discovery = CapabilityDiscoveryEngine(
            skill_registry=self.skills,
            tool_registry=self.tools,
            agent_registry=self.agents,
            integration_registry=self.integrations,
        )

    def plan_capabilities(self, user_request: str) -> CapabilityDiscoveryPlan:
        """Analyze user request and selectively return only relevant capabilities."""
        return self.discovery.discover_capabilities(user_request)

    def get_system_summary(self) -> Dict[str, Any]:
        """Return comprehensive system health and registry metrics."""
        return {
            "status": "HEALTHY",
            "registered_skills": len(self.skills.list_all()),
            "registered_tools": len(self.tools.list_all()),
            "registered_agents": len(self.agents.list_all()),
            "registered_integrations": len(self.integrations.list_all()),
            "registered_ui_libraries": len(self.ui_intelligence.registry.list_all()),
            "verified_external_repositories": [
                i.name for i in self.integrations.list_all()
            ],
            "integrations_status": {
                i.integration_id: i.status.value for i in self.integrations.list_all()
            },
        }


# Singleton instance for high-efficiency reuse across the framework
_default_core: Optional[EngineeringIntelligenceCore] = None


def get_intelligence_core(root_dir: Optional[Path] = None) -> EngineeringIntelligenceCore:
    global _default_core
    if _default_core is None:
        _default_core = EngineeringIntelligenceCore(root_dir)
    return _default_core
