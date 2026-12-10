"""Pre-assignment Engineering Capability Validator distinguishing Declared vs Executable vs Verified states."""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.openclone.engineering.roles import EngineeringRoleRegistry
from src.openclone.engineering.skills import EngineeringSkillRegistry
from src.openclone.engineering.task_routing import TaskRoutingResult
from src.openclone.engineering.technologies import TechnologyCatalogRegistry
from src.openclone.intelligence.agent_registry import AgentRegistry
from src.openclone.intelligence.tool_registry import ToolRegistry


class CapabilityEvidenceLevel(str, enum.Enum):
    DECLARED = "DECLARED"
    AVAILABLE = "AVAILABLE"
    IMPLEMENTED = "IMPLEMENTED"
    EXECUTABLE = "EXECUTABLE"
    VERIFIED = "VERIFIED"


@dataclass
class ValidationCheckResult:
    valid: bool
    evidence_level: CapabilityEvidenceLevel
    checks_passed: List[str] = field(default_factory=list)
    gaps: List[str] = field(default_factory=list)
    missing_roles: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    unavailable_tools: List[str] = field(default_factory=list)
    unsupported_technologies: List[str] = field(default_factory=list)
    unmapped_agents: List[str] = field(default_factory=list)
    missing_verifier: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "valid": self.valid,
            "evidence_level": self.evidence_level.value,
            "checks_passed": self.checks_passed,
            "gaps": self.gaps,
            "missing_roles": self.missing_roles,
            "missing_skills": self.missing_skills,
            "unavailable_tools": self.unavailable_tools,
            "unsupported_technologies": self.unsupported_technologies,
            "unmapped_agents": self.unmapped_agents,
            "missing_verifier": self.missing_verifier,
        }


class EngineeringCapabilityValidator:
    """Validates roles, skills, agent compatibility, live tool availability, technologies, permissions & verifier."""

    def __init__(
        self,
        role_reg: Optional[EngineeringRoleRegistry] = None,
        skill_reg: Optional[EngineeringSkillRegistry] = None,
        tech_reg: Optional[TechnologyCatalogRegistry] = None,
        tool_reg: Optional[ToolRegistry] = None,
        agent_reg: Optional[AgentRegistry] = None,
    ):
        self.role_reg = role_reg or EngineeringRoleRegistry()
        self.skill_reg = skill_reg or EngineeringSkillRegistry()
        self.tech_reg = tech_reg or TechnologyCatalogRegistry()
        self.tool_reg = tool_reg or ToolRegistry()
        self.agent_reg = agent_reg or AgentRegistry()

    def validate_routing_plan(self, routing: TaskRoutingResult) -> ValidationCheckResult:
        checks_passed: List[str] = []
        gaps: List[str] = []
        missing_roles: List[str] = []
        missing_skills: List[str] = []
        unavailable_tools: List[str] = []
        unsupported_technologies: List[str] = []
        unmapped_agents: List[str] = []

        all_roles = routing.primary_roles + routing.supporting_roles + routing.verification_roles
        for rid in all_roles:
            role = self.role_reg.get_role(rid)
            if not role:
                missing_roles.append(rid)
                gaps.append(f"Role '{rid}' is missing from EngineeringRoleRegistry.")
            else:
                agents = self.agent_reg.find_agents_for_role(rid)
                if not agents:
                    unmapped_agents.append(rid)
                    gaps.append(f"Role '{rid}' has no compatible specialist agent mapped.")
        if not missing_roles:
            checks_passed.append("All assigned roles exist in EngineeringRoleRegistry.")
        if not unmapped_agents:
            checks_passed.append("All assigned roles map to compatible specialist agents.")

        # Skills check
        for sid in routing.required_skills:
            if not self.skill_reg.get_skill(sid):
                missing_skills.append(sid)
                gaps.append(f"Skill '{sid}' is missing from EngineeringSkillRegistry.")
        if not missing_skills:
            checks_passed.append("All required skills verified in EngineeringSkillRegistry.")

        # Technology support check
        for tname in routing.required_technologies:
            if not self.tech_reg.find_by_name(tname):
                unsupported_technologies.append(tname)
                gaps.append(f"Technology '{tname}' is unsupported/unregistered in TechnologyCatalogRegistry.")
        if not unsupported_technologies:
            checks_passed.append("All required technologies registered in TechnologyCatalogRegistry.")

        # Live tool availability check
        for tid in routing.required_tools:
            status = self.tool_reg.verify_tool_availability(tid)
            if not status["available"]:
                unavailable_tools.append(tid)
                gaps.append(f"Tool '{tid}' not live-available ({status['status']}).")
        if not unavailable_tools:
            checks_passed.append("All required tools live-available on host.")

        # Verifier check
        missing_verifier = len(routing.verification_roles) == 0
        if missing_verifier:
            gaps.append("No verification role assigned.")
        else:
            checks_passed.append("Independent verification role assigned.")

        valid = len(gaps) == 0
        if valid and all(self.skill_reg.get_skill(s).is_verified for s in routing.required_skills if self.skill_reg.get_skill(s)):
            level = CapabilityEvidenceLevel.VERIFIED
        elif valid:
            level = CapabilityEvidenceLevel.EXECUTABLE
        elif not missing_roles and not missing_skills:
            level = CapabilityEvidenceLevel.AVAILABLE
        else:
            level = CapabilityEvidenceLevel.DECLARED

        return ValidationCheckResult(
            valid=valid,
            evidence_level=level,
            checks_passed=checks_passed,
            gaps=gaps,
            missing_roles=missing_roles,
            missing_skills=missing_skills,
            unavailable_tools=unavailable_tools,
            unsupported_technologies=unsupported_technologies,
            unmapped_agents=unmapped_agents,
            missing_verifier=missing_verifier,
        )
