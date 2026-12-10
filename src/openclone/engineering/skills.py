"""OpenClone Engineering Skill Registry.

Defines, indexes, and validates engineering skills across domains,
supporting intelligent skill selection for project planning.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from .taxonomy import EngineeringDomain

logger = logging.getLogger("openclone.engineering.skills")


class SkillProficiency(str, Enum):
    FOUNDATIONAL = "FOUNDATIONAL"
    BEGINNER = "BEGINNER"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED = "ADVANCED"
    EXPERT = "EXPERT"


@dataclass
class EngineeringSkill:
    skill_id: str
    name: str
    domain: EngineeringDomain
    category: str
    description: str
    required_knowledge: List[str] = field(default_factory=list)
    related_technologies: List[str] = field(default_factory=list)
    related_roles: List[str] = field(default_factory=list)
    validation_criteria: List[str] = field(default_factory=list)
    version: str = "2.2.0"
    department_id: str = "software-architecture"
    related_frameworks: List[str] = field(default_factory=list)
    related_tools: List[str] = field(default_factory=list)
    related_agents: List[str] = field(default_factory=list)
    prerequisites: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    declared_proficiency: SkillProficiency = SkillProficiency.INTERMEDIATE
    verified_evidence: List[str] = field(default_factory=list)

    @property
    def is_verified(self) -> bool:
        return len(self.verified_evidence) > 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "domain": self.domain.value,
            "department_id": self.department_id,
            "category": self.category,
            "description": self.description,
            "related_technologies": self.related_technologies,
            "related_frameworks": self.related_frameworks,
            "related_tools": self.related_tools,
            "related_roles": self.related_roles,
            "related_agents": self.related_agents,
            "prerequisites": self.prerequisites,
            "dependencies": self.dependencies,
            "declared_proficiency": self.declared_proficiency.value,
            "verified": self.is_verified,
            "verified_evidence": self.verified_evidence,
            "version": self.version,
        }


class EngineeringSkillRegistry:
    """Master registry of engineering skills across the 23 domains."""

    _instance: Optional["EngineeringSkillRegistry"] = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self.skills: Dict[str, EngineeringSkill] = {}
        self._populate_canonical_skills()
        self._initialized = True

    def _populate_canonical_skills(self) -> None:
        skills = [
            EngineeringSkill(
                skill_id="skill.frontend.responsive_design",
                name="Responsive Layout Engineering",
                domain=EngineeringDomain.DOMAIN_05_FRONTEND,
                category="Frontend UI",
                description="Engineering fluid grid layouts, CSS media queries, and touch-optimized interfaces",
                related_technologies=["CSS3", "Tailwind CSS", "React", "Vue"],
                related_roles=["frontend-engineer", "ui-designer"],
            ),
            EngineeringSkill(
                skill_id="skill.frontend.accessibility_wcag",
                name="WCAG 2.1 AA Accessibility Verification",
                domain=EngineeringDomain.DOMAIN_04_UX_UI,
                category="Accessibility",
                description="Ensuring screen reader support, keyboard navigation, and 4.5:1 color contrast ratios",
                related_technologies=["ARIA", "axe-core", "Pa11y"],
                related_roles=["accessibility-specialist", "frontend-engineer"],
            ),
            EngineeringSkill(
                skill_id="skill.backend.modular_monolith",
                name="Modular Monolith Service Decomposition",
                domain=EngineeringDomain.DOMAIN_06_BACKEND,
                category="Architecture",
                description="Structuring single-deployment backends with strict interface boundaries between modules",
                related_technologies=["Python", "Go", "Java", "TypeScript"],
                related_roles=["backend-engineer", "principal-architect"],
            ),
            EngineeringSkill(
                skill_id="skill.database.schema_migrations",
                name="Zero-Downtime Database Schema Evolution",
                domain=EngineeringDomain.DOMAIN_08_DATABASE,
                category="Database",
                description="Applying expand-and-contract parallel column additions and non-locking table updates",
                related_technologies=["PostgreSQL", "Alembic", "Prisma", "Flyway"],
                related_roles=["database-engineer", "backend-engineer"],
            ),
            EngineeringSkill(
                skill_id="skill.security.stride_threat_modeling",
                name="STRIDE Threat Vector Analysis",
                domain=EngineeringDomain.DOMAIN_12_SECURITY,
                category="Application Security",
                description="Decomposing software architectures against spoofing, tampering, repudiation, information disclosure, DoS, and elevation of privilege",
                related_technologies=["OWASP Top 10", "Semgrep", "Bandit"],
                related_roles=["security-engineer", "threat-modeler"],
            ),
            EngineeringSkill(
                skill_id="skill.system_design.capacity_modeling",
                name="Quantitative Capacity & Scale Modeling",
                domain=EngineeringDomain.DOMAIN_10_SYSTEM_DESIGN,
                category="System Design",
                description="Calculating QPS, storage growth, network bandwidth, IOPS, and memory cache requirements",
                related_technologies=["CapacityEstimator", "Redis", "CDN"],
                related_roles=["solution-architect", "distributed-systems-engineer"],
            ),
            EngineeringSkill(
                skill_id="skill.ai.model_routing_and_budgeting",
                name="AI Model Routing and Context Budgeting",
                domain=EngineeringDomain.DOMAIN_11_AI,
                category="AI Engineering",
                description="Optimizing model selection, inference routing, prompt token budgets, and fallback tiers",
                related_technologies=["MIE", "OpenAI", "Anthropic", "Gemini", "Ollama"],
                related_roles=["ai-engineer", "prompt-engineer"],
            ),
        ]
        for s in skills:
            self.skills[s.skill_id] = s

        # Canonical progression dependency chain + runtime SKILL.md registry bridge
        progression = [
            EngineeringSkill(
                skill_id="skill.frontend.react",
                name="React Development",
                domain=EngineeringDomain.DOMAIN_05_FRONTEND,
                department_id="frontend-engineering",
                category="Frontend",
                description="Component composition, hooks, accessibility, and state management in React.",
                related_technologies=["TypeScript", "JavaScript", "React", "HTML", "CSS"],
                related_frameworks=["React"],
                related_tools=["npm"],
                related_roles=["frontend-engineer", "ui-engineer", "full-stack-engineer"],
                related_agents=["frontend-agent"],
                declared_proficiency=SkillProficiency.ADVANCED,
            ),
            EngineeringSkill(
                skill_id="skill.frontend.nextjs",
                name="Next.js Development",
                domain=EngineeringDomain.DOMAIN_05_FRONTEND,
                department_id="frontend-engineering",
                category="Frontend",
                description="App Router, SSR/SSG, metadata, and hybrid React routing.",
                related_technologies=["TypeScript", "React", "Next.js"],
                related_frameworks=["Next.js"],
                related_tools=["npm"],
                related_roles=["frontend-engineer", "full-stack-engineer"],
                related_agents=["frontend-agent"],
                prerequisites=["skill.frontend.react"],
                dependencies=["skill.frontend.react"],
                declared_proficiency=SkillProficiency.ADVANCED,
            ),
            EngineeringSkill(
                skill_id="skill.frontend.server_components",
                name="Server Components",
                domain=EngineeringDomain.DOMAIN_05_FRONTEND,
                department_id="frontend-engineering",
                category="Frontend",
                description="Streaming RSC boundaries, zero-secret client serialization, and server actions.",
                related_technologies=["TypeScript", "React", "Next.js"],
                related_frameworks=["Next.js"],
                related_tools=["npm"],
                related_roles=["frontend-engineer", "full-stack-engineer"],
                related_agents=["frontend-agent"],
                prerequisites=["skill.frontend.nextjs"],
                dependencies=["skill.frontend.nextjs"],
                declared_proficiency=SkillProficiency.EXPERT,
            ),
            EngineeringSkill(
                skill_id="skill.fullstack.nextjs",
                name="Full-Stack Next.js Engineering",
                domain=EngineeringDomain.DOMAIN_05_FRONTEND,
                department_id="frontend-engineering",
                category="Full-Stack",
                description="End-to-end Next.js UI + API handlers + Postgres/ORM integration.",
                related_technologies=["TypeScript", "Next.js", "PostgreSQL", "Redis"],
                related_frameworks=["Next.js", "Express.js"],
                related_tools=["npm", "pytest"],
                related_roles=["full-stack-engineer", "backend-engineer", "database-engineer"],
                related_agents=["frontend-agent", "backend-agent", "database-agent"],
                prerequisites=["skill.frontend.server_components"],
                dependencies=["skill.frontend.server_components", "skill.backend.modular_monolith"],
                declared_proficiency=SkillProficiency.EXPERT,
            ),
        ]
        for s in progression:
            self.skills[s.skill_id] = s
        self.sync_from_framework_skills()

    def sync_from_framework_skills(self) -> int:
        """Bridge skills discovered in src.openclone.skills.engine.SkillRegistry without duplicating definitions."""
        try:
            from src.openclone.skills.engine import SkillRegistry
            fw_reg = SkillRegistry()
            added = 0
            cat_domain = {
                "design": EngineeringDomain.DOMAIN_04_UX_UI,
                "ux": EngineeringDomain.DOMAIN_04_UX_UI,
                "frontend": EngineeringDomain.DOMAIN_05_FRONTEND,
                "backend": EngineeringDomain.DOMAIN_06_BACKEND,
                "api": EngineeringDomain.DOMAIN_07_API,
                "database": EngineeringDomain.DOMAIN_08_DATABASE,
                "architecture": EngineeringDomain.DOMAIN_09_SOFTWARE_ARCHITECTURE,
                "ai": EngineeringDomain.DOMAIN_11_AI,
                "ai-ml": EngineeringDomain.DOMAIN_11_AI,
                "security": EngineeringDomain.DOMAIN_12_SECURITY,
                "reliability": EngineeringDomain.DOMAIN_17_RELIABILITY,
                "accessibility": EngineeringDomain.DOMAIN_04_UX_UI,
            }
            for s in fw_reg.list_all():
                if s.id not in self.skills:
                    dom = cat_domain.get(s.category, EngineeringDomain.DOMAIN_09_SOFTWARE_ARCHITECTURE)
                    self.skills[s.id] = EngineeringSkill(
                        skill_id=s.id,
                        name=s.name,
                        domain=dom,
                        category=s.category,
                        description=s.description,
                        dependencies=list(s.dependencies),
                        prerequisites=list(s.dependencies),
                        validation_criteria=list(s.finish_gates or s.verification),
                        version=s.version,
                    )
                    added += 1
            return added
        except Exception:
            return 0

    def register_skill(self, skill: EngineeringSkill) -> None:
        self.skills[skill.skill_id] = skill

    def get_skill(self, skill_id: str) -> Optional[EngineeringSkill]:
        return self.skills.get(skill_id)

    def resolve_prerequisite_chain(self, skill_id: str) -> List[str]:
        """Resolve topological prerequisite order for a skill safely without cycles."""
        visited: Set[str] = set()
        order: List[str] = []

        def dfs(sid: str) -> None:
            if sid in visited:
                return
            visited.add(sid)
            sk = self.skills.get(sid)
            if not sk:
                return
            for pre in sk.prerequisites:
                dfs(pre)
            order.append(sid)

        dfs(skill_id)
        return order

    def record_verification_evidence(self, skill_id: str, evidence: str) -> bool:
        sk = self.get_skill(skill_id)
        if not sk or not evidence:
            return False
        if evidence not in sk.verified_evidence:
            sk.verified_evidence.append(evidence)
        return True

    def list_skills(self, domain: Optional[EngineeringDomain] = None, category: Optional[str] = None) -> List[EngineeringSkill]:
        items = list(self.skills.values())
        if domain:
            items = [s for s in items if s.domain == domain]
        if category:
            items = [s for s in items if s.category.lower() == category.lower()]
        return items
