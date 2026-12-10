"""Controlled, review-gated Evolution Manager for Engineering Roles, Skills, Technologies, and Tools."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.openclone.engineering.roles import EngineeringRole, EngineeringRoleRegistry
from src.openclone.engineering.skills import EngineeringSkill, EngineeringSkillRegistry, SkillProficiency
from src.openclone.engineering.taxonomy import EngineeringDomain
from src.openclone.engineering.technologies import TechnologyCatalogRegistry, TechnologyCategory, TechnologyItem
from src.openclone.intelligence.tool_registry import ToolCategory, ToolDescriptor, ToolRegistry


@dataclass
class EvolutionProposal:
    proposal_id: str
    entity_type: str  # role, skill, technology, tool
    entity_id: str
    payload: Dict[str, Any]
    status: str = "PENDING_REVIEW"  # PENDING_REVIEW, APPROVED, REJECTED
    reason: str = ""


class RegistryEvolutionManager:
    """Manages versioned, review-gated proposals so generated definitions are never auto-trusted or auto-verified."""

    def __init__(
        self,
        role_reg: Optional[EngineeringRoleRegistry] = None,
        skill_reg: Optional[EngineeringSkillRegistry] = None,
        tech_reg: Optional[TechnologyCatalogRegistry] = None,
        tool_reg: Optional[ToolRegistry] = None,
    ):
        self.role_reg = role_reg or EngineeringRoleRegistry()
        self.skill_reg = skill_reg or EngineeringSkillRegistry()
        self.tech_reg = tech_reg or TechnologyCatalogRegistry()
        self.tool_reg = tool_reg or ToolRegistry()
        self.proposals: Dict[str, EvolutionProposal] = {}
        self.deprecated_entities: Dict[str, str] = {}

    def propose_role(self, role: EngineeringRole, reason: str = "Discovered specialization") -> EvolutionProposal:
        pid = f"prop-{uuid.uuid4().hex[:8]}"
        prop = EvolutionProposal(pid, "role", role.role_id, {"role": role}, reason=reason)
        self.proposals[pid] = prop
        return prop

    def propose_skill(self, skill: EngineeringSkill, reason: str = "Discovered skill") -> EvolutionProposal:
        # Never automatically trust or verify generated skill proposals
        skill.verified_evidence = []
        skill.declared_proficiency = SkillProficiency.FOUNDATIONAL
        pid = f"prop-{uuid.uuid4().hex[:8]}"
        prop = EvolutionProposal(pid, "skill", skill.skill_id, {"skill": skill}, reason=reason)
        self.proposals[pid] = prop
        return prop

    def propose_technology(self, tech: TechnologyItem, reason: str = "Discovered technology") -> EvolutionProposal:
        pid = f"prop-{uuid.uuid4().hex[:8]}"
        prop = EvolutionProposal(pid, "technology", tech.tech_id, {"tech": tech}, reason=reason)
        self.proposals[pid] = prop
        return prop

    def propose_tool(self, tool: ToolDescriptor, reason: str = "Discovered tool") -> EvolutionProposal:
        # Never grant elevated permissions automatically
        tool.required_permissions = ["read"]
        pid = f"prop-{uuid.uuid4().hex[:8]}"
        prop = EvolutionProposal(pid, "tool", tool.id, {"tool": tool}, reason=reason)
        self.proposals[pid] = prop
        return prop

    def approve_proposal(self, proposal_id: str, human_reviewer: str, approved: bool = True) -> EvolutionProposal:
        if not human_reviewer or not human_reviewer.strip():
            raise PermissionError("Human reviewer identity required to approve registry evolution.")
        prop = self.proposals.get(proposal_id)
        if not prop:
            raise KeyError(f"Unknown evolution proposal '{proposal_id}'.")
        if not approved:
            prop.status = "REJECTED"
            return prop

        if prop.entity_type == "role":
            role: EngineeringRole = prop.payload["role"]
            if self.role_reg.get_role(role.role_id) is None:
                self.role_reg.register_role(role)
        elif prop.entity_type == "skill":
            skill: EngineeringSkill = prop.payload["skill"]
            if self.skill_reg.get_skill(skill.skill_id) is None:
                self.skill_reg.register_skill(skill)
        elif prop.entity_type == "technology":
            tech: TechnologyItem = prop.payload["tech"]
            if self.tech_reg.get_technology(tech.tech_id) is None:
                self.tech_reg.register_technology(tech)
        elif prop.entity_type == "tool":
            tool: ToolDescriptor = prop.payload["tool"]
            if self.tool_reg.get(tool.id) is None:
                self.tool_reg.register(tool)

        prop.status = "APPROVED"
        return prop

    def deprecate_entity(self, entity_id: str, reason: str) -> None:
        self.deprecated_entities[entity_id] = reason
