"""Intelligent Engineering Task Routing Engine connecting departments, roles, skills, tech, tools, and agents."""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any, Dict, List, Optional

from src.openclone.engineering.graph import KnowledgeGraphEngine
from src.openclone.engineering.roles import EngineeringRoleRegistry
from src.openclone.engineering.skills import EngineeringSkillRegistry
from src.openclone.engineering.technologies import TechnologyCatalogRegistry
from src.openclone.intelligence.agent_registry import AgentRegistry
from src.openclone.intelligence.tool_registry import ToolRegistry, ToolStatus
from src.openclone.workforce.departments import DepartmentRegistry


@dataclass
class RoutingWeights:
    task_relevance: float = 0.40
    skill_match: float = 0.25
    tool_availability: float = 0.20
    historical_evidence: float = 0.15


@dataclass
class TaskRoutingResult:
    task_description: str
    task_category: str
    complexity: str
    departments: List[str]
    primary_roles: List[str]
    supporting_roles: List[str]
    optional_roles: List[str]
    review_roles: List[str]
    verification_roles: List[str]
    required_skills: List[str]
    required_technologies: List[str]
    required_tools: List[str]
    selected_agents: List[str]
    execution_order: List[str]
    confidence: float
    needs_clarification: bool
    routing_explanation: str
    role_agent_map: Dict[str, List[str]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_description": self.task_description,
            "task_category": self.task_category,
            "complexity": self.complexity,
            "departments": self.departments,
            "primary_roles": self.primary_roles,
            "supporting_roles": self.supporting_roles,
            "optional_roles": self.optional_roles,
            "review_roles": self.review_roles,
            "verification_roles": self.verification_roles,
            "required_skills": self.required_skills,
            "required_technologies": self.required_technologies,
            "required_tools": self.required_tools,
            "selected_agents": self.selected_agents,
            "execution_order": self.execution_order,
            "confidence": round(self.confidence, 3),
            "needs_clarification": self.needs_clarification,
            "routing_explanation": self.routing_explanation,
            "role_agent_map": self.role_agent_map,
        }


class EngineeringTaskRouter:
    """Scores and routes engineering tasks cleanly to roles, skills, tools, technologies, and agents."""

    def __init__(
        self,
        weights: Optional[RoutingWeights] = None,
        dept_reg: Optional[DepartmentRegistry] = None,
        role_reg: Optional[EngineeringRoleRegistry] = None,
        skill_reg: Optional[EngineeringSkillRegistry] = None,
        tech_reg: Optional[TechnologyCatalogRegistry] = None,
        tool_reg: Optional[ToolRegistry] = None,
        agent_reg: Optional[AgentRegistry] = None,
    ):
        self.weights = weights or RoutingWeights()
        self.dept_reg = dept_reg or DepartmentRegistry()
        self.role_reg = role_reg or EngineeringRoleRegistry()
        self.skill_reg = skill_reg or EngineeringSkillRegistry()
        self.tech_reg = tech_reg or TechnologyCatalogRegistry()
        self.tool_reg = tool_reg or ToolRegistry()
        self.agent_reg = agent_reg or AgentRegistry()
        self.graph = KnowledgeGraphEngine()
        self.graph.build_ecosystem_graph()

    def _has_any(self, q: str, terms: tuple[str, ...]) -> bool:
        return any(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", q) for term in terms)

    def route_task(self, task_description: str, historical_success_rate: Optional[float] = None) -> TaskRoutingResult:
        q = (task_description or "").strip().lower()
        depts = [d.department_id for d in self.dept_reg.classify(task_description)[:4]]

        # Archetype pattern matching without forcing every specialist on every task
        if not q or len(q.split()) < 2:
            return TaskRoutingResult(
                task_description=task_description,
                task_category="ambiguous",
                complexity="LOW",
                departments=["software-architecture"],
                primary_roles=["principal-architect"],
                supporting_roles=[],
                optional_roles=[],
                review_roles=[],
                verification_roles=["independent-verifier"],
                required_skills=["universal-project-intelligence"],
                required_technologies=[],
                required_tools=["tool-python"],
                selected_agents=["agent-project-intelligence-architect", "agent-independent-verifier"],
                execution_order=["principal-architect", "independent-verifier"],
                confidence=0.35,
                needs_clarification=True,
                routing_explanation="Task description is ambiguous (<2 tokens); human clarification required before assigning build specialists.",
                role_agent_map={"principal-architect": ["agent-project-intelligence-architect"]},
            )

        primary: List[str] = []
        supporting: List[str] = []
        optional: List[str] = []
        review: List[str] = ["principal-architect"]
        verification: List[str] = ["qa-engineer"]
        skills: List[str] = []
        techs: List[str] = []
        tools: List[str] = ["tool-git"]
        category = "general_engineering"
        relevance_hits = 0

        if self._has_any(q, ("ai agent", "llm", "rag", "embedding", "prompt", "copilot", "mcp agent", "vector retrieval")):
            category = "ai_agent_development"
            primary.extend(["ai-engineer", "ai-agent-engineer", "llm-engineer"])
            supporting.extend(["backend-engineer", "security-engineer"])
            if self._has_any(q, ("rag", "vector", "embedding")):
                supporting.append("rag-engineer")
                techs.extend(["Retrieval-Augmented Generation", "Embeddings", "Vector Databases"])
            verification = ["qa-engineer", "independent-verifier"]
            skills.extend(["ai-engineering", "agent-engineering", "loop-engineering"])
            techs.extend(["Python", "Large Language Models", "Agent Architectures"])
            tools.extend(["tool-python", "tool-pytest"])
            relevance_hits += 3

        if self._has_any(q, ("rest api", "api", "endpoint", "express", "fastapi", "graphql", "backend service", "backend")):
            if category == "general_engineering":
                category = "rest_api_development"
            for r in ("backend-engineer", "api-engineer"):
                if r not in primary:
                    primary.append(r)
            for r in ("database-engineer", "security-engineer"):
                if r not in supporting:
                    supporting.append(r)
            skills.extend(["api-engineering", "backend-engineering", "saas-security-baseline"])
            techs.extend(["Python", "FastAPI", "PostgreSQL"])
            tools.extend(["tool-python", "tool-pytest"])
            relevance_hits += 3

        if self._has_any(q, ("saas", "full-stack", "fullstack", "nextjs", "next.js", "react", "frontend", "ui", "dashboard")):
            if category == "general_engineering":
                category = "fullstack_saas" if self._has_any(q, ("saas", "full-stack", "fullstack")) else "frontend_ui"
            for r in ("frontend-engineer", "ui-engineer", "full-stack-engineer"):
                if r not in primary:
                    primary.append(r)
            for r in ("backend-engineer", "database-engineer", "design-systems-engineer"):
                if r not in supporting:
                    supporting.append(r)
            skills.extend(["ui-ux-engineering", "frontend-engineering", "skill.fullstack.nextjs"])
            techs.extend(["TypeScript", "React", "Next.js", "PostgreSQL"])
            tools.extend(["tool-npm", "tool-python"])
            relevance_hits += 3

        if self._has_any(q, ("observability", "monitoring", "telemetry", "opentelemetry", "prometheus", "logging", "alerting")):
            if category == "general_engineering":
                category = "observability_system"
            if "observability-engineer" not in primary:
                primary.append("observability-engineer")
            for r in ("backend-engineer", "platform-engineer"):
                if r not in supporting:
                    supporting.append(r)
            verification = ["site-reliability-engineer"]
            skills.extend(["backend-observability-engineering", "reliability-engineering"])
            techs.extend(["Docker", "Python", "Redis"])
            tools.extend(["tool-python"])
            relevance_hits += 3

        if self._has_any(q, ("deploy", "deployment", "kubernetes", "docker", "terraform", "aws", "cloud", "ci/cd", "saas deployment")):
            if category == "general_engineering":
                category = "saas_deployment"
            for r in ("platform-engineer", "devops-engineer"):
                if r not in primary:
                    primary.append(r)
            for r in ("cloud-engineer", "security-engineer"):
                if r not in supporting:
                    supporting.append(r)
            if "site-reliability-engineer" not in verification:
                verification.append("site-reliability-engineer")
            skills.extend(["harness-engineering", "saas-security-baseline"])
            techs.extend(["Docker", "Kubernetes", "Terraform", "AWS"])
            relevance_hits += 3

        if self._has_any(q, ("database", "postgres", "postgresql", "sql", "schema", "migration", "drizzle", "prisma", "redis")):
            if category == "general_engineering":
                category = "database_engineering"
            if "backend-engineer" not in primary and "database-engineer" not in primary:
                primary.append("database-engineer")
            elif "database-engineer" not in primary and "database-engineer" not in supporting:
                supporting.append("database-engineer")
            for r in ("backend-engineer", "data-architect"):
                if r not in supporting and r not in primary:
                    supporting.append(r)
            skills.extend(["database-engineering", "skill.database.schema_migrations"])
            techs.extend(["PostgreSQL", "SQL", "Redis"])
            tools.extend(["tool-python"])
            relevance_hits += 2

        if self._has_any(q, ("reverse", "reverse engineer", "audit repo", "existing repository", "brownfield", "codebase")):
            if category == "general_engineering":
                category = "repository_audit"
            primary.append("reverse-engineer")
            supporting.append("security-engineer")
            verification = ["independent-verifier"]
            skills.extend(["reverse-engineering", "harness-engineering"])
            tools.extend(["tool-python", "tool-git"])
            relevance_hits += 2

        if not primary:
            # Generic domain match fallback via EngineeringRoleRegistry
            matched_role = self.role_reg.match_role_for_task(task_description)
            primary.append(matched_role)
            optional.append("software-engineer")
            tools.append("tool-python")
            relevance_hits = 1

        # Deduplicate cleanly while keeping role tier boundaries disjoint
        primary = list(dict.fromkeys(primary))
        supporting = [r for r in dict.fromkeys(supporting) if r not in primary]
        verification = list(dict.fromkeys(verification))
        skills = list(dict.fromkeys(skills))
        techs = list(dict.fromkeys(techs))
        tools = list(dict.fromkeys(tools))

        role_agent_map = self.agent_reg.resolve_agents_for_roles(primary + supporting + verification)
        selected_agents = sorted({ag for ags in role_agent_map.values() for ag in ags})

        # Compute configurable score across relevance, skills, tool availability, and historical signal
        avail_count = sum(1 for tid in tools if self.tool_reg.verify_tool_availability(tid).get("available"))
        tool_score = avail_count / max(1, len(tools))
        skill_score = min(1.0, len(skills) / 2.0) if skills else 0.4
        rel_score = min(1.0, relevance_hits / 3.0)
        hist_score = historical_success_rate if historical_success_rate is not None else 0.85

        confidence = (
            self.weights.task_relevance * rel_score
            + self.weights.skill_match * skill_score
            + self.weights.tool_availability * tool_score
            + self.weights.historical_evidence * hist_score
        )
        needs_clarification = confidence < 0.65

        complexity = "HIGH" if len(primary) + len(supporting) >= 4 else ("MEDIUM" if len(primary) >= 2 else "LOW")
        execution_order = primary + supporting + review + verification

        explanation = (
            f"Classified as '{category}' ({complexity} complexity); matched {len(depts)} dept(s), "
            f"{len(primary)} primary + {len(supporting)} supporting + {len(verification)} verification roles "
            f"(tool readiness={tool_score:.0%}, confidence={confidence:.2f})."
        )

        return TaskRoutingResult(
            task_description=task_description,
            task_category=category,
            complexity=complexity,
            departments=depts,
            primary_roles=primary,
            supporting_roles=supporting,
            optional_roles=optional,
            review_roles=review,
            verification_roles=verification,
            required_skills=skills,
            required_technologies=techs,
            required_tools=tools,
            selected_agents=selected_agents,
            execution_order=execution_order,
            confidence=confidence,
            needs_clarification=needs_clarification,
            routing_explanation=explanation,
            role_agent_map=role_agent_map,
        )
