"""OpenClone Capability Discovery Engine for intent-driven, selective capability activation."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set
import re

from .skill_registry import SkillDescriptor, SkillRegistry
from .tool_registry import ToolDescriptor, ToolRegistry
from .agent_registry import AgentDescriptor, AgentRegistry
from .integration_registry import IntegrationDescriptor, IntegrationRegistry


@dataclass
class CapabilityDiscoveryPlan:
    """Deliberate execution plan containing selectively discovered capabilities."""
    user_intent: str
    identified_sectors: List[str]
    selected_skills: List[SkillDescriptor]
    selected_tools: List[ToolDescriptor]
    selected_agents: List[AgentDescriptor]
    selected_integrations: List[IntegrationDescriptor]
    rationale: Dict[str, str] = field(default_factory=dict)
    selective_activation_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_intent": self.user_intent,
            "identified_sectors": self.identified_sectors,
            "selected_skills": [s.id for s in self.selected_skills],
            "selected_tools": [t.id for t in self.selected_tools],
            "selected_agents": [a.id for a in self.selected_agents],
            "selected_integrations": [i.integration_id for i in self.selected_integrations],
            "rationale": self.rationale,
            "selective_activation_count": self.selective_activation_count,
        }


class CapabilityDiscoveryEngine:
    """Discovers and selectively activates the exact capabilities needed for any engineering request."""

    SECTOR_KEYWORDS = {
        "architecture": ["architect", "system design", "decomposition", "monolith", "microservice", "scale", "infrastructure"],
        "frontend": ["frontend", "ui", "ux", "react", "vue", "tailwind", "web page", "landing page", "client", "interface", "uilora", "forgeui", "uiverse", "component"],
        "ui_ux": ["typography", "spacing", "taste", "luxury", "theme", "dark mode", "wcag", "contrast", "visual", "anti-slop", "animation"],
        "backend": ["backend", "api", "database", "postgres", "sql", "migration", "endpoint", "graphql", "rest"],
        "security": ["security", "auth", "token", "jwt", "threat", "stride", "penetration", "encryption", "rbac"],
        "machine_learning": ["ml", "machine learning", "deep learning", "classifier", "neural", "xgboost", "predict", "model"],
        "research": ["research", "trend", "reddit", "scrape", "crawl", "latest", "consensus"],
        "reverse_engineering": ["reverse engineer", "decompile", "binary", "disassemble", "inspect binary"],
        "documentation": ["docs", "documentation", "readme", "write-up", "humanize", "specification"],
        "visualization": ["diagram", "mermaid", "flowchart", "sequence", "er diagram", "visual chart"],
    }

    def __init__(
        self,
        skill_registry: SkillRegistry,
        tool_registry: ToolRegistry,
        agent_registry: AgentRegistry,
        integration_registry: IntegrationRegistry,
    ):
        self.skills = skill_registry
        self.tools = tool_registry
        self.agents = agent_registry
        self.integrations = integration_registry

    def discover_capabilities(self, request_text: str) -> CapabilityDiscoveryPlan:
        """Analyze user request and select ONLY matching skills, tools, and integrations."""
        req_lower = request_text.lower()
        matched_sectors: List[str] = []

        for sector, keywords in self.SECTOR_KEYWORDS.items():
            if any(re.search(r"\b" + re.escape(kw) + r"\b", req_lower) for kw in keywords):
                matched_sectors.append(sector)

        # Default fallback to architecture and code engineering if no specific sector identified
        if not matched_sectors:
            matched_sectors = ["architecture"]

        # Selectively discover skills
        discovered_skills = self.skills.discover_by_intent(request_text, threshold=0.15)
        # Supplement with sector skills if intent keywords were broad
        if not discovered_skills:
            for s in self.skills.list_all():
                if s.category.value in matched_sectors and s not in discovered_skills:
                    discovered_skills.append(s)
        # Cap to most relevant to avoid over-activation
        selected_skills = discovered_skills[:5]

        # Select matching agents
        selected_agents: List[AgentDescriptor] = []
        for s in selected_skills:
            for ag in self.agents.list_all():
                if s.id in ag.primary_skills or s.id in ag.secondary_skills:
                    if ag not in selected_agents:
                        selected_agents.append(ag)

        # Always include Project Intelligence Architect if architectural planning is required
        pia = self.agents.get("agent-project-intelligence-architect")
        if pia and pia not in selected_agents and ("architecture" in matched_sectors or len(matched_sectors) > 2):
            selected_agents.insert(0, pia)

        # Select tools mapped to agents and skills
        selected_tools: List[ToolDescriptor] = []
        for ag in selected_agents:
            for tid in ag.allowed_tools:
                tool = self.tools.get(tid)
                if tool and tool not in selected_tools:
                    selected_tools.append(tool)

        # Select integrations mapped to sectors
        selected_integrations: List[IntegrationDescriptor] = []
        sector_to_integration = {
            "architecture": ["ponytail"],
            "frontend": ["hallmark", "uilora", "forgeui-com", "forgeui-org"],
            "ui_ux": ["impeccable", "taste-skill", "uiverse"],
            "research": ["last30days", "scrapling"],
            "reverse_engineering": ["rea"],
            "documentation": ["humanizer"],
            "visualization": ["diagram-design"],
        }
        for sec in matched_sectors:
            for iid in sector_to_integration.get(sec, []):
                integ = self.integrations.get(iid)
                if integ and integ.enabled and integ not in selected_integrations:
                    selected_integrations.append(integ)

        # Build rationales
        rationales = {}
        for s in selected_skills:
            rationales[s.id] = f"Activated based on keyword/intent match with sector {s.category.value}"
        for i in selected_integrations:
            rationales[i.integration_id] = f"Integrated repository capability matching {i.category.value}"

        return CapabilityDiscoveryPlan(
            user_intent=request_text,
            identified_sectors=matched_sectors,
            selected_skills=selected_skills,
            selected_tools=selected_tools,
            selected_agents=selected_agents,
            selected_integrations=selected_integrations,
            rationale=rationales,
            selective_activation_count=len(selected_skills) + len(selected_tools) + len(selected_integrations),
        )
