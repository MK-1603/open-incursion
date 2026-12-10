"""OpenClone Technology Catalog & Intelligence Registry.

Maintains multi-criteria evaluation matrices, compatibility rules,
and trade-off models across programming languages, frameworks, databases, and runtimes.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from .taxonomy import EngineeringDomain

logger = logging.getLogger("openclone.engineering.technologies")


class TechnologyCategory(str, Enum):
    LANGUAGE = "language"
    FRAMEWORK = "framework"
    DATABASE = "database"
    INFRASTRUCTURE = "infrastructure"
    AI_MODEL_TOOL = "ai_model_tool"
    TESTING_TOOL = "testing_tool"


@dataclass
class TechnologyItem:
    tech_id: str
    name: str
    category: TechnologyCategory
    domain: EngineeringDomain
    maturity_tier: str = "PRODUCTION_STABLE"
    strengths: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    recommended_for: List[str] = field(default_factory=list)
    alternatives: List[str] = field(default_factory=list)
    license: str = "MIT"
    description: str = ""
    related_skills: List[str] = field(default_factory=list)
    related_roles: List[str] = field(default_factory=list)
    related_frameworks: List[str] = field(default_factory=list)
    related_tools: List[str] = field(default_factory=list)
    compatibility: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    version_info: str = "current-lts"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tech_id": self.tech_id,
            "name": self.name,
            "category": self.category.value,
            "domain": self.domain.value,
            "description": self.description,
            "maturity_tier": self.maturity_tier,
            "strengths": self.strengths,
            "limitations": self.limitations,
            "recommended_for": self.recommended_for,
            "alternatives": self.alternatives,
            "related_skills": self.related_skills,
            "related_roles": self.related_roles,
            "related_frameworks": self.related_frameworks,
            "related_tools": self.related_tools,
            "compatibility": self.compatibility,
            "dependencies": self.dependencies,
            "version_info": self.version_info,
            "license": self.license,
        }


class TechnologyCatalogRegistry:
    """Master technology intelligence catalog."""

    _instance: Optional["TechnologyCatalogRegistry"] = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self.technologies: Dict[str, TechnologyItem] = {}
        self._populate_canonical_technologies()
        self._initialized = True

    def _populate_canonical_technologies(self) -> None:
        items = [
            TechnologyItem(
                tech_id="tech.lang.python",
                name="Python",
                category=TechnologyCategory.LANGUAGE,
                domain=EngineeringDomain.DOMAIN_06_BACKEND,
                strengths=["Rapid development", "Massive AI/ML ecosystem", "Clear readable syntax"],
                limitations=["GIL concurrency limits", "Interpreted CPU performance"],
                recommended_for=["AI/ML systems", "Backend APIs", "Data engineering", "Automation"],
                alternatives=["Go", "Rust", "TypeScript"],
            ),
            TechnologyItem(
                tech_id="tech.lang.typescript",
                name="TypeScript",
                category=TechnologyCategory.LANGUAGE,
                domain=EngineeringDomain.DOMAIN_05_FRONTEND,
                strengths=["Static type safety", "Universal browser/Node runtime", "Extensive npm registry"],
                limitations=["Complex type configurations", "Build transpilation step"],
                recommended_for=["Modern web apps", "Full-stack Node services", "Design systems"],
                alternatives=["JavaScript", "Dart", "Rust"],
            ),
            TechnologyItem(
                tech_id="tech.framework.fastapi",
                name="FastAPI",
                category=TechnologyCategory.FRAMEWORK,
                domain=EngineeringDomain.DOMAIN_07_API,
                strengths=["Native async ASGI throughput", "Automatic OpenAPI/Swagger generation", "Pydantic validation"],
                limitations=["Async DB ORM learning curve"],
                recommended_for=["High-performance REST APIs", "AI microservices"],
                alternatives=["Flask", "Django Ninja", "Go Gin"],
            ),
            TechnologyItem(
                tech_id="tech.framework.react",
                name="React",
                category=TechnologyCategory.FRAMEWORK,
                domain=EngineeringDomain.DOMAIN_05_FRONTEND,
                strengths=["Massive ecosystem", "Component reusability", "Next.js SSR support"],
                limitations=["Client bundle size if unoptimized", "State management fragmentation"],
                recommended_for=["Interactive web dashboards", "Enterprise SaaS UIs"],
                alternatives=["Vue.js", "Svelte", "Angular"],
            ),
            TechnologyItem(
                tech_id="tech.db.postgresql",
                name="PostgreSQL",
                category=TechnologyCategory.DATABASE,
                domain=EngineeringDomain.DOMAIN_08_DATABASE,
                strengths=["ACID transactions", "Row-Level Security (RLS)", "Rich JSONB and Vector extensions"],
                limitations=["Vertical write scaling limits beyond 20k writes/sec"],
                recommended_for=["Primary transactional data", "Multi-tenant SaaS", "Relational models"],
                alternatives=["MySQL", "CockroachDB", "SQLite"],
            ),
            TechnologyItem(
                tech_id="tech.db.sqlite",
                name="SQLite",
                category=TechnologyCategory.DATABASE,
                domain=EngineeringDomain.DOMAIN_08_DATABASE,
                strengths=["Zero configuration", "Embedded local execution", "Rock-solid reliability"],
                limitations=["Single writer lock concurrency limit"],
                recommended_for=["Local control-plane", "Desktop apps", "Audit ledgers", "Mobile offline cache"],
                alternatives=["PostgreSQL", "DuckDB", "Turso"],
            ),
            TechnologyItem(
                tech_id="tech.infra.docker",
                name="Docker",
                category=TechnologyCategory.INFRASTRUCTURE,
                domain=EngineeringDomain.DOMAIN_15_INFRASTRUCTURE,
                strengths=["Reproducible runtime environments", "Standardized container packaging"],
                limitations=["Container image size overhead"],
                recommended_for=["Service isolation", "CI/CD builds", "Deployment artifacts"],
                alternatives=["Podman", "Containerd"],
            ),
        ]
        for item in items:
            self.technologies[item.tech_id] = item

        extra_specs = [
            # Languages
            ("tech.lang.javascript", "JavaScript", TechnologyCategory.LANGUAGE, EngineeringDomain.DOMAIN_05_FRONTEND, ["Node.js", "React", "Express.js"], ["frontend-engineer", "backend-engineer"]),
            ("tech.lang.go", "Go", TechnologyCategory.LANGUAGE, EngineeringDomain.DOMAIN_06_BACKEND, ["Docker", "Kubernetes"], ["backend-engineer", "distributed-systems-engineer"]),
            ("tech.lang.rust", "Rust", TechnologyCategory.LANGUAGE, EngineeringDomain.DOMAIN_06_BACKEND, ["Docker"], ["systems-engineer", "backend-engineer"]),
            ("tech.lang.java", "Java", TechnologyCategory.LANGUAGE, EngineeringDomain.DOMAIN_06_BACKEND, ["Spring Boot"], ["backend-engineer"]),
            ("tech.lang.csharp", "C#", TechnologyCategory.LANGUAGE, EngineeringDomain.DOMAIN_06_BACKEND, ["Docker"], ["backend-engineer"]),
            ("tech.lang.sql", "SQL", TechnologyCategory.LANGUAGE, EngineeringDomain.DOMAIN_08_DATABASE, ["PostgreSQL", "MySQL", "SQLite"], ["database-engineer", "analytics-engineer"]),
            # Frontend
            ("tech.framework.nextjs", "Next.js", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_05_FRONTEND, ["React", "TypeScript"], ["frontend-engineer", "full-stack-engineer"]),
            ("tech.framework.vue", "Vue", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_05_FRONTEND, ["TypeScript", "JavaScript"], ["frontend-engineer"]),
            ("tech.framework.angular", "Angular", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_05_FRONTEND, ["TypeScript"], ["frontend-engineer"]),
            ("tech.framework.svelte", "Svelte", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_05_FRONTEND, ["TypeScript", "JavaScript"], ["frontend-engineer"]),
            ("tech.lang.html", "HTML", TechnologyCategory.LANGUAGE, EngineeringDomain.DOMAIN_05_FRONTEND, ["CSS", "React"], ["frontend-engineer", "ui-engineer"]),
            ("tech.lang.css", "CSS", TechnologyCategory.LANGUAGE, EngineeringDomain.DOMAIN_04_UX_UI, ["HTML", "React"], ["ui-engineer", "ux-engineer"]),
            # Backend
            ("tech.framework.nodejs", "Node.js", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_06_BACKEND, ["TypeScript", "JavaScript", "Express.js", "NestJS"], ["backend-engineer", "full-stack-engineer"]),
            ("tech.framework.expressjs", "Express.js", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_07_API, ["Node.js", "TypeScript"], ["backend-engineer", "api-engineer"]),
            ("tech.framework.django", "Django", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_06_BACKEND, ["Python", "PostgreSQL"], ["backend-engineer"]),
            ("tech.framework.nestjs", "NestJS", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_07_API, ["Node.js", "TypeScript"], ["backend-engineer", "api-engineer"]),
            ("tech.framework.spring_boot", "Spring Boot", TechnologyCategory.FRAMEWORK, EngineeringDomain.DOMAIN_06_BACKEND, ["Java", "PostgreSQL"], ["backend-engineer"]),
            # Database
            ("tech.db.mysql", "MySQL", TechnologyCategory.DATABASE, EngineeringDomain.DOMAIN_08_DATABASE, ["SQL"], ["database-engineer"]),
            ("tech.db.mongodb", "MongoDB", TechnologyCategory.DATABASE, EngineeringDomain.DOMAIN_08_DATABASE, ["Node.js", "Python"], ["database-engineer", "backend-engineer"]),
            ("tech.db.redis", "Redis", TechnologyCategory.DATABASE, EngineeringDomain.DOMAIN_08_DATABASE, ["Docker", "Node.js", "Python"], ["backend-engineer", "performance-engineer"]),
            ("tech.db.vector", "Vector Databases", TechnologyCategory.DATABASE, EngineeringDomain.DOMAIN_08_DATABASE, ["PostgreSQL", "RAG", "Embeddings"], ["rag-engineer", "database-engineer"]),
            # AI Technologies
            ("tech.ai.llm", "Large Language Models", TechnologyCategory.AI_MODEL_TOOL, EngineeringDomain.DOMAIN_11_AI, ["Python", "Embeddings", "RAG"], ["ai-engineer", "llm-engineer"]),
            ("tech.ai.embeddings", "Embeddings", TechnologyCategory.AI_MODEL_TOOL, EngineeringDomain.DOMAIN_11_AI, ["Vector Databases", "RAG"], ["rag-engineer", "ai-engineer"]),
            ("tech.ai.rag", "Retrieval-Augmented Generation", TechnologyCategory.AI_MODEL_TOOL, EngineeringDomain.DOMAIN_11_AI, ["Embeddings", "Vector Databases", "Large Language Models"], ["rag-engineer", "ai-engineer"]),
            ("tech.ai.agents", "Agent Architectures", TechnologyCategory.AI_MODEL_TOOL, EngineeringDomain.DOMAIN_11_AI, ["Large Language Models", "Python"], ["ai-agent-engineer", "ai-engineer"]),
            ("tech.ai.evals", "Model Evaluation", TechnologyCategory.AI_MODEL_TOOL, EngineeringDomain.DOMAIN_11_AI, ["Python", "Large Language Models"], ["ai-research-engineer", "mlops-engineer"]),
            ("tech.ai.serving", "Model Serving", TechnologyCategory.AI_MODEL_TOOL, EngineeringDomain.DOMAIN_11_AI, ["Docker", "Kubernetes", "Python"], ["mlops-engineer", "ai-infrastructure-engineer"]),
            ("tech.ai.finetuning", "Fine-Tuning", TechnologyCategory.AI_MODEL_TOOL, EngineeringDomain.DOMAIN_11_AI, ["Python", "Large Language Models"], ["deep-learning-engineer", "machine-learning-engineer"]),
            # Infrastructure
            ("tech.infra.kubernetes", "Kubernetes", TechnologyCategory.INFRASTRUCTURE, EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, ["Docker", "Terraform"], ["platform-engineer", "devops-engineer"]),
            ("tech.infra.terraform", "Terraform", TechnologyCategory.INFRASTRUCTURE, EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, ["AWS", "Azure", "Google Cloud"], ["infrastructure-engineer", "platform-engineer"]),
            ("tech.infra.aws", "AWS", TechnologyCategory.INFRASTRUCTURE, EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, ["Terraform", "Docker", "Kubernetes"], ["cloud-engineer", "cloud-security-engineer"]),
            ("tech.infra.azure", "Azure", TechnologyCategory.INFRASTRUCTURE, EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, ["Terraform", "Docker"], ["cloud-engineer"]),
            ("tech.infra.gcp", "Google Cloud", TechnologyCategory.INFRASTRUCTURE, EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, ["Terraform", "Docker", "Kubernetes"], ["cloud-engineer"]),
            ("tech.infra.vercel", "Vercel", TechnologyCategory.INFRASTRUCTURE, EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, ["Next.js", "TypeScript"], ["frontend-engineer", "release-engineer"]),
        ]
        for tid, name, cat, dom, compat, roles in extra_specs:
            if tid not in self.technologies:
                self.technologies[tid] = TechnologyItem(
                    tech_id=tid,
                    name=name,
                    category=cat,
                    domain=dom,
                    description=f"{name} ({cat.value}) tracked in OpenClone Technology Catalog.",
                    compatibility=compat,
                    related_roles=roles,
                )

    def register_technology(self, item: TechnologyItem) -> None:
        self.technologies[item.tech_id] = item

    def get_technology(self, tech_id: str) -> Optional[TechnologyItem]:
        return self.technologies.get(tech_id)

    def find_by_name(self, name: str) -> Optional[TechnologyItem]:
        nl = name.lower()
        for t in self.technologies.values():
            if t.name.lower() == nl or t.tech_id.lower() == nl:
                return t
        return None

    def get_compatible_technologies(self, tech_id_or_name: str) -> List[TechnologyItem]:
        item = self.get_technology(tech_id_or_name) or self.find_by_name(tech_id_or_name)
        if not item:
            return []
        out = []
        for c_name in item.compatibility:
            match = self.find_by_name(c_name)
            if match:
                out.append(match)
        return out

    def list_technologies(self, category: Optional[TechnologyCategory] = None) -> List[TechnologyItem]:
        if category:
            return [t for t in self.technologies.values() if t.category == category]
        return list(self.technologies.values())
