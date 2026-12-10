"""OpenClone Master Engineering Role Registry.

Indexes, validates, and discovers workforce roles across all 23 Engineering Domains,
binding seamlessly to the 73 workforce worker contracts.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .taxonomy import EngineeringDomain
from src.openclone.runtime.workforce import load_workers

logger = logging.getLogger("openclone.engineering.roles")


@dataclass
class EngineeringRole:
    role_id: str
    name: str
    domain: EngineeringDomain
    division: str
    tier: int = 1
    responsibilities: List[str] = field(default_factory=list)
    required_skills: List[str] = field(default_factory=list)
    optional_skills: List[str] = field(default_factory=list)
    technologies: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    expected_outputs: List[str] = field(default_factory=list)
    related_agents: List[str] = field(default_factory=list)
    description: str = ""
    department_id: str = "software-architecture"
    secondary_responsibilities: List[str] = field(default_factory=list)
    required_knowledge: List[str] = field(default_factory=list)
    required_languages: List[str] = field(default_factory=list)
    required_frameworks: List[str] = field(default_factory=list)
    required_methodologies: List[str] = field(default_factory=list)
    role_dependencies: List[str] = field(default_factory=list)
    collaboration_requirements: List[str] = field(default_factory=list)
    proficiency_expectations: str = "ADVANCED"
    testing_responsibilities: List[str] = field(default_factory=list)
    security_responsibilities: List[str] = field(default_factory=list)
    performance_responsibilities: List[str] = field(default_factory=list)
    production_responsibilities: List[str] = field(default_factory=list)
    validation_requirements: List[str] = field(default_factory=list)
    version: str = "2.2.0"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role_id": self.role_id,
            "name": self.name,
            "domain": self.domain.value,
            "department_id": self.department_id,
            "division": self.division,
            "tier": self.tier,
            "responsibilities": self.responsibilities,
            "secondary_responsibilities": self.secondary_responsibilities,
            "required_knowledge": self.required_knowledge,
            "required_languages": self.required_languages,
            "required_frameworks": self.required_frameworks,
            "required_methodologies": self.required_methodologies,
            "required_skills": self.required_skills,
            "technologies": self.technologies,
            "tools": self.tools,
            "expected_outputs": self.expected_outputs,
            "role_dependencies": self.role_dependencies,
            "collaboration_requirements": self.collaboration_requirements,
            "proficiency_expectations": self.proficiency_expectations,
            "testing_responsibilities": self.testing_responsibilities,
            "security_responsibilities": self.security_responsibilities,
            "performance_responsibilities": self.performance_responsibilities,
            "production_responsibilities": self.production_responsibilities,
            "validation_requirements": self.validation_requirements,
            "related_agents": self.related_agents,
            "description": self.description,
            "version": self.version,
        }


class EngineeringRoleRegistry:
    """Central registry of all 73 workforce roles mapped to the 23 Engineering Domains."""

    _instance: Optional["EngineeringRoleRegistry"] = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self.roles: Dict[str, EngineeringRole] = {}
        self._load_from_workforce()
        self._register_canonical_specializations()
        self._initialized = True

    def _map_domain_to_department(self, domain: EngineeringDomain) -> str:
        mapping = {
            EngineeringDomain.DOMAIN_01_PRODUCT: "product-management",
            EngineeringDomain.DOMAIN_02_REQUIREMENTS: "product-management",
            EngineeringDomain.DOMAIN_04_UX_UI: "uiux-engineering",
            EngineeringDomain.DOMAIN_05_FRONTEND: "frontend-engineering",
            EngineeringDomain.DOMAIN_06_BACKEND: "backend-engineering",
            EngineeringDomain.DOMAIN_07_API: "backend-engineering",
            EngineeringDomain.DOMAIN_08_DATABASE: "database-engineering",
            EngineeringDomain.DOMAIN_09_SOFTWARE_ARCHITECTURE: "software-architecture",
            EngineeringDomain.DOMAIN_10_SYSTEM_DESIGN: "software-architecture",
            EngineeringDomain.DOMAIN_11_AI: "ai-engineering",
            EngineeringDomain.DOMAIN_12_SECURITY: "security-engineering",
            EngineeringDomain.DOMAIN_15_INFRASTRUCTURE: "infrastructure-engineering",
            EngineeringDomain.DOMAIN_16_QUALITY: "quality-assurance",
            EngineeringDomain.DOMAIN_17_RELIABILITY: "devops-engineering",
            EngineeringDomain.DOMAIN_20_REVERSE_ENGINEERING: "reverse-engineering",
        }
        return mapping.get(domain, "software-architecture")

    def _map_division_to_domain(self, division: str, role_id: str) -> EngineeringDomain:
        d = division.lower()
        r = role_id.lower()
        if "security" in d or "appsec" in r or "threat" in r:
            return EngineeringDomain.DOMAIN_12_SECURITY
        elif "quality" in d or "test" in r or "verifier" in r:
            return EngineeringDomain.DOMAIN_16_QUALITY
        elif "product" in d or "requirements" in r:
            return EngineeringDomain.DOMAIN_01_PRODUCT if "product" in r else EngineeringDomain.DOMAIN_02_REQUIREMENTS
        elif "ux" in d or "design" in d:
            return EngineeringDomain.DOMAIN_04_UX_UI
        elif "frontend" in d or "react" in r or "vue" in r:
            return EngineeringDomain.DOMAIN_05_FRONTEND
        elif "backend" in d or "backend" in r or "api" in r:
            return EngineeringDomain.DOMAIN_06_BACKEND
        elif "data" in d or "database" in d or "dba" in r:
            return EngineeringDomain.DOMAIN_08_DATABASE
        elif "architecture" in d:
            return EngineeringDomain.DOMAIN_09_SOFTWARE_ARCHITECTURE
        elif "ai" in d or "ml" in d or "agent" in r or "prompt" in r:
            return EngineeringDomain.DOMAIN_11_AI
        elif "mobile" in d or "flutter" in r or "android" in r:
            return EngineeringDomain.DOMAIN_13_MOBILE
        elif "desktop" in d or "electron" in r or "tauri" in r:
            return EngineeringDomain.DOMAIN_14_DESKTOP
        elif "devops" in d or "platform" in d or "release" in r or "cloud" in r:
            return EngineeringDomain.DOMAIN_15_INFRASTRUCTURE
        elif "sre" in r or "reliability" in r:
            return EngineeringDomain.DOMAIN_17_RELIABILITY
        elif "reverse" in r or "evolution" in r:
            return EngineeringDomain.DOMAIN_20_REVERSE_ENGINEERING
        return EngineeringDomain.DOMAIN_21_PROJECT_DELIVERY

    def _load_from_workforce(self) -> None:
        """Load and map workers from the runtime workforce registry."""
        raw_workers = load_workers()
        for role_id, details in raw_workers.items():
            division = details.get("division", "specialized")
            domain = self._map_division_to_domain(division, role_id)
            name = role_id.replace("-", " ").title()
            role = EngineeringRole(
                role_id=role_id,
                name=name,
                domain=domain,
                department_id=self._map_domain_to_department(domain),
                division=division,
                tier=details.get("tier", 1),
                responsibilities=details.get("responsibilities", []) or [f"Execute {name} deliverables"],
                required_skills=details.get("capabilities", []),
                technologies=details.get("tools", []),
                tools=details.get("tools", []),
                expected_outputs=details.get("outputs", []),
                testing_responsibilities=["Unit and integration verification for owned modules"],
                security_responsibilities=["Adhere to workspace security boundaries and secret hygiene"],
                validation_requirements=["Automated verification pass required before sign-off"],
                description=details.get("description", f"Specialist worker role {name}"),
            )
            self.roles[role_id] = role

    def _register_canonical_specializations(self) -> None:
        """Ensure complete Part-4 engineering specializations are resolvable without duplicating worker IDs."""
        canonical = [
            ("software-engineer", "Software Engineer", EngineeringDomain.DOMAIN_06_BACKEND, "software", ["backend-engineering"], ["Python", "TypeScript"], ["pytest", "git"], ["software-developer"]),
            ("senior-software-engineer", "Senior Software Engineer", EngineeringDomain.DOMAIN_06_BACKEND, "software", ["backend-engineering", "architecture-design"], ["Python", "TypeScript"], ["pytest", "git"], ["backend-engineer"]),
            ("staff-software-engineer", "Staff Software Engineer", EngineeringDomain.DOMAIN_09_SOFTWARE_ARCHITECTURE, "software", ["backend-architecture", "system-design-engineering"], ["Python", "Go", "TypeScript"], ["git", "pytest"], ["principal-architect"]),
            ("principal-software-engineer", "Principal Software Engineer", EngineeringDomain.DOMAIN_09_SOFTWARE_ARCHITECTURE, "architecture", ["backend-architecture", "system-design-engineering"], ["Python", "Go", "TypeScript"], ["git", "pytest"], ["principal-architect"]),
            ("full-stack-engineer", "Full-Stack Engineer", EngineeringDomain.DOMAIN_05_FRONTEND, "software", ["frontend-engineering", "backend-engineering", "database-engineering"], ["TypeScript", "React", "Next.js", "PostgreSQL"], ["npm", "pytest", "git"], ["frontend-agent", "backend-agent"]),
            ("api-engineer", "API Engineer", EngineeringDomain.DOMAIN_07_API, "backend", ["api-engineering", "backend-engineering"], ["Python", "FastAPI", "TypeScript", "Express.js"], ["pytest", "git"], ["backend-agent"]),
            ("platform-engineer", "Platform Engineer", EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, "platform", ["harness-engineering", "devops-engineering"], ["Docker", "Kubernetes", "Terraform"], ["git", "docker"], ["devops-release-agent"]),
            ("site-reliability-engineer", "Site Reliability Engineer", EngineeringDomain.DOMAIN_17_RELIABILITY, "reliability", ["reliability-engineering", "backend-observability-engineering"], ["Docker", "Kubernetes"], ["pytest", "git"], ["performance-reliability-agent"]),
            ("release-engineer", "Release Engineer", EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, "platform", ["devops-engineering", "harness-engineering"], ["Docker", "Git"], ["git", "python"], ["devops-release-agent"]),
            ("build-engineer", "Build Engineer", EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, "platform", ["frontend-engineering", "devops-engineering"], ["TypeScript", "Python", "Docker"], ["npm", "pytest", "git"], ["devops-release-agent"]),
            ("developer-experience-engineer", "Developer Experience Engineer", EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, "platform", ["agent-engineering", "harness-engineering"], ["Python", "TypeScript"], ["python", "npm", "git"], ["orchestrator"]),
            ("solutions-architect", "Solutions Architect", EngineeringDomain.DOMAIN_10_SYSTEM_DESIGN, "architecture", ["system-design-engineering", "backend-architecture"], ["PostgreSQL", "Docker", "AWS"], ["git"], ["product-architect-agent"]),
            ("enterprise-architect", "Enterprise Architect", EngineeringDomain.DOMAIN_09_SOFTWARE_ARCHITECTURE, "architecture", ["system-design-engineering", "saas-security-baseline"], ["PostgreSQL", "Kubernetes"], ["git"], ["product-architect-agent"]),
            ("systems-architect", "Systems Architect", EngineeringDomain.DOMAIN_10_SYSTEM_DESIGN, "architecture", ["system-design-engineering", "reliability-engineering"], ["Python", "Go", "PostgreSQL"], ["git"], ["product-architect-agent"]),
            ("distributed-systems-engineer", "Distributed Systems Engineer", EngineeringDomain.DOMAIN_10_SYSTEM_DESIGN, "systems", ["async-processing-engineering", "caching-engineering", "reliability-engineering"], ["Go", "Python", "Redis", "PostgreSQL"], ["pytest", "docker"], ["backend-agent"]),
            ("integration-engineer", "Integration Engineer", EngineeringDomain.DOMAIN_07_API, "systems", ["api-engineering", "backend-engineering"], ["Python", "TypeScript"], ["pytest", "git"], ["integration-agent"]),
            ("systems-engineer", "Systems Engineer", EngineeringDomain.DOMAIN_15_INFRASTRUCTURE, "systems", ["reliability-engineering", "harness-engineering"], ["Python", "Go", "Docker"], ["python", "git"], ["performance-reliability-agent"]),
            ("performance-engineer", "Performance Engineer", EngineeringDomain.DOMAIN_17_RELIABILITY, "reliability", ["caching-engineering", "reliability-engineering"], ["Python", "Redis", "PostgreSQL"], ["pytest"], ["performance-reliability-agent"]),
            ("llm-engineer", "LLM Engineer", EngineeringDomain.DOMAIN_11_AI, "ai", ["ai-engineering", "ai-context-engineering"], ["Python", "Large Language Models", "Model Evaluation"], ["python", "pytest"], ["ai-engineering-agent"]),
            ("ai-agent-engineer", "AI Agent Engineer", EngineeringDomain.DOMAIN_11_AI, "ai", ["ai-engineering", "agent-engineering", "loop-engineering"], ["Python", "Agent Architectures", "Large Language Models"], ["python", "pytest"], ["ai-engineering-agent"]),
            ("ai-automation-engineer", "AI Automation Engineer", EngineeringDomain.DOMAIN_11_AI, "ai", ["ai-engineering", "loop-engineering", "harness-engineering"], ["Python", "Agent Architectures"], ["python", "pytest"], ["ai-engineering-agent"]),
            ("mlops-engineer", "MLOps Engineer", EngineeringDomain.DOMAIN_11_AI, "ai", ["ai-engineering", "devops-engineering"], ["Python", "Docker", "Kubernetes", "Model Serving"], ["python", "docker"], ["ai-engineering-agent"]),
            ("rag-engineer", "RAG Engineer", EngineeringDomain.DOMAIN_11_AI, "ai", ["ai-engineering", "database-engineering"], ["Python", "RAG", "Embeddings", "pgvector", "PostgreSQL"], ["python", "pytest"], ["ai-engineering-agent"]),
            ("ai-infrastructure-engineer", "AI Infrastructure Engineer", EngineeringDomain.DOMAIN_11_AI, "ai", ["ai-engineering", "harness-engineering"], ["Python", "Docker", "Kubernetes", "Model Serving"], ["python", "docker"], ["ai-engineering-agent"]),
            ("ai-research-engineer", "AI Research Engineer", EngineeringDomain.DOMAIN_11_AI, "ai", ["ai-engineering", "universal-project-intelligence"], ["Python", "Large Language Models", "Model Evaluation"], ["python", "pytest"], ["ai-engineering-agent"]),
            ("deep-learning-engineer", "Deep Learning Engineer", EngineeringDomain.DOMAIN_11_AI, "ai", ["ai-engineering", "model-evaluation"], ["Python", "Fine-Tuning"], ["python", "pytest"], ["ai-engineering-agent"]),
            ("analytics-engineer", "Analytics Engineer", EngineeringDomain.DOMAIN_08_DATABASE, "data", ["database-engineering"], ["SQL", "PostgreSQL"], ["pytest"], ["database-agent"]),
            ("data-architect", "Data Architect", EngineeringDomain.DOMAIN_08_DATABASE, "data", ["database-engineering", "multi-tenant-engineering"], ["PostgreSQL", "SQL", "pgvector"], ["pytest"], ["database-agent"]),
            ("data-platform-engineer", "Data Platform Engineer", EngineeringDomain.DOMAIN_08_DATABASE, "data", ["database-engineering", "async-processing-engineering"], ["Python", "SQL", "PostgreSQL"], ["pytest"], ["database-agent"]),
            ("data-quality-engineer", "Data Quality Engineer", EngineeringDomain.DOMAIN_08_DATABASE, "data", ["database-engineering", "testing"], ["Python", "SQL", "PostgreSQL"], ["pytest"], ["test-qa-agent"]),
            ("security-engineer", "Security Engineer", EngineeringDomain.DOMAIN_12_SECURITY, "security", ["saas-security-baseline", "harness-engineering"], ["Python", "PostgreSQL", "Docker"], ["python", "git"], ["agent-security-architect", "security-agent"]),
            ("qa-engineer", "QA Engineer", EngineeringDomain.DOMAIN_16_QUALITY, "quality", ["loop-engineering", "harness-engineering"], ["Python", "TypeScript"], ["pytest", "npm"], ["agent-qa-automation", "test-qa-agent"]),
            ("reverse-engineer", "Reverse Engineer", EngineeringDomain.DOMAIN_20_REVERSE_ENGINEERING, "reverse", ["reverse-engineering"], ["Python", "SQL", "TypeScript"], ["python", "git"], ["agent-reverse-engineer", "reverse-engineering-agent"]),
            ("ui-ux-designer", "UI/UX Designer", EngineeringDomain.DOMAIN_04_UX_UI, "design", ["ui-ux-engineering", "ux-pro"], ["CSS", "HTML", "React"], ["npm"], ["agent-uiux-auditor", "ui-design-agent"]),
            ("application-security-engineer", "Application Security Engineer", EngineeringDomain.DOMAIN_12_SECURITY, "security", ["saas-security-baseline", "api-engineering"], ["Python", "TypeScript"], ["pytest", "git"], ["security-agent"]),
            ("product-security-engineer", "Product Security Engineer", EngineeringDomain.DOMAIN_12_SECURITY, "security", ["saas-security-baseline", "harness-engineering"], ["Python", "PostgreSQL"], ["pytest"], ["security-agent"]),
            ("cloud-security-engineer", "Cloud Security Engineer", EngineeringDomain.DOMAIN_12_SECURITY, "security", ["saas-security-baseline", "infrastructure"], ["AWS", "Docker", "Kubernetes", "Terraform"], ["git"], ["security-agent"]),
            ("infrastructure-security-engineer", "Infrastructure Security Engineer", EngineeringDomain.DOMAIN_12_SECURITY, "security", ["saas-security-baseline", "harness-engineering"], ["Docker", "Kubernetes", "Terraform"], ["git"], ["security-agent"]),
            ("devsecops-engineer", "DevSecOps Engineer", EngineeringDomain.DOMAIN_12_SECURITY, "security", ["saas-security-baseline", "devops-engineering"], ["Docker", "Kubernetes", "Python"], ["git", "pytest"], ["security-agent"]),
            ("iam-engineer", "Identity and Access Management Engineer", EngineeringDomain.DOMAIN_12_SECURITY, "security", ["saas-security-baseline", "multi-tenant-engineering"], ["PostgreSQL", "Python", "TypeScript"], ["pytest"], ["security-agent"]),
            ("sdet", "Software Development Engineer in Test", EngineeringDomain.DOMAIN_16_QUALITY, "quality", ["loop-engineering", "harness-engineering"], ["Python", "TypeScript"], ["pytest", "npm"], ["test-qa-agent"]),
            ("performance-test-engineer", "Performance Test Engineer", EngineeringDomain.DOMAIN_16_QUALITY, "quality", ["reliability-engineering", "caching-engineering"], ["Python"], ["pytest"], ["test-qa-agent"]),
            ("reliability-test-engineer", "Reliability Test Engineer", EngineeringDomain.DOMAIN_16_QUALITY, "quality", ["reliability-engineering", "loop-engineering"], ["Python"], ["pytest"], ["test-qa-agent"]),
            ("security-test-engineer", "Security Test Engineer", EngineeringDomain.DOMAIN_16_QUALITY, "quality", ["saas-security-baseline", "strix-pentest-adapter"], ["Python"], ["pytest"], ["security-agent"]),
            ("independent-verifier", "Independent Verifier", EngineeringDomain.DOMAIN_16_QUALITY, "quality", ["harness-engineering", "loop-engineering"], ["Python"], ["pytest", "git"], ["independent-verifier-agent"]),
            ("observability-engineer", "Observability Engineer", EngineeringDomain.DOMAIN_17_RELIABILITY, "observability", ["backend-observability-engineering", "reliability-engineering"], ["Python", "TypeScript", "Docker"], ["pytest"], ["performance-reliability-agent"]),
            ("monitoring-engineer", "Monitoring Engineer", EngineeringDomain.DOMAIN_17_RELIABILITY, "observability", ["backend-observability-engineering"], ["Docker", "Kubernetes"], ["pytest"], ["performance-reliability-agent"]),
            ("production-engineer", "Production Engineer", EngineeringDomain.DOMAIN_17_RELIABILITY, "observability", ["reliability-engineering", "devops-engineering"], ["Docker", "Kubernetes"], ["git", "pytest"], ["performance-reliability-agent"]),
            ("incident-response-engineer", "Incident Response Engineer", EngineeringDomain.DOMAIN_17_RELIABILITY, "observability", ["backend-observability-engineering", "reliability-engineering"], ["Python", "Docker"], ["git", "pytest"], ["performance-reliability-agent"]),
            ("resilience-engineer", "Resilience Engineer", EngineeringDomain.DOMAIN_17_RELIABILITY, "observability", ["reliability-engineering", "loop-engineering"], ["Python", "Redis", "PostgreSQL"], ["pytest"], ["performance-reliability-agent"]),
            ("product-engineer", "Product Engineer", EngineeringDomain.DOMAIN_01_PRODUCT, "product", ["ui-ux-engineering", "frontend-engineering", "backend-engineering"], ["TypeScript", "React", "Next.js"], ["npm", "pytest"], ["frontend-agent", "product-architect-agent"]),
            ("technical-product-manager", "Technical Product Manager", EngineeringDomain.DOMAIN_01_PRODUCT, "product", ["universal-project-intelligence", "requirements-engineering"], ["Markdown"], ["git"], ["product-requirements-agent"]),
            ("ui-engineer", "UI Engineer", EngineeringDomain.DOMAIN_05_FRONTEND, "design", ["ui-ux-engineering", "frontend-engineering"], ["TypeScript", "React", "CSS", "HTML"], ["npm"], ["frontend-agent", "ui-design-agent"]),
            ("ux-engineer", "UX Engineer", EngineeringDomain.DOMAIN_04_UX_UI, "design", ["ux-pro", "ui-ux-engineering"], ["TypeScript", "React", "CSS"], ["npm"], ["ux-research-agent"]),
            ("design-systems-engineer", "Design Systems Engineer", EngineeringDomain.DOMAIN_04_UX_UI, "design", ["design-system-engineering", "ui-ux-engineering"], ["TypeScript", "React", "CSS"], ["npm"], ["ui-design-agent"]),
            ("interaction-designer", "Interaction Designer", EngineeringDomain.DOMAIN_04_UX_UI, "design", ["motion-design", "ui-ux-engineering"], ["CSS", "React", "TypeScript"], ["npm"], ["ui-design-agent"]),
            ("documentation-engineer", "Documentation Engineer", EngineeringDomain.DOMAIN_21_PROJECT_DELIVERY, "documentation", ["agent-engineering"], ["Markdown", "Python"], ["git"], ["documentation-agent"]),
            ("developer-advocate", "Developer Advocate", EngineeringDomain.DOMAIN_21_PROJECT_DELIVERY, "documentation", ["api-engineering", "frontend-engineering"], ["Python", "TypeScript", "Markdown"], ["git"], ["documentation-agent"]),
            ("technical-enablement-engineer", "Technical Enablement Engineer", EngineeringDomain.DOMAIN_21_PROJECT_DELIVERY, "documentation", ["universal-project-intelligence"], ["Markdown", "Python"], ["git"], ["documentation-agent"]),
        ]
        for rid, name, dom, div, skills, techs, tools, agents in canonical:
            if rid not in self.roles:
                dept = self._map_domain_to_department(dom)
                self.roles[rid] = EngineeringRole(
                    role_id=rid,
                    name=name,
                    domain=dom,
                    department_id=dept,
                    division=div,
                    responsibilities=[f"Deliver production artifacts for {name} role"],
                    required_skills=skills,
                    required_languages=[t for t in techs if t in ("Python", "JavaScript", "TypeScript", "Go", "Rust", "Java", "C#", "SQL")],
                    required_frameworks=[t for t in techs if t in ("React", "Next.js", "Vue", "Angular", "Svelte", "FastAPI", "Django", "Express.js", "NestJS", "Spring Boot")],
                    technologies=techs,
                    tools=tools,
                    expected_outputs=[f"{name} specification and verified implementation"],
                    related_agents=agents,
                    testing_responsibilities=["Verify functionality via automated test suite"],
                    security_responsibilities=["Enforce least privilege and secret hygiene"],
                    validation_requirements=["Independent verification gate pass"],
                    description=f"Canonical specialization: {name} ({dept}).",
                )

    def get_role(self, role_id: str) -> Optional[EngineeringRole]:
        return self.roles.get(role_id)

    def register_role(self, role: EngineeringRole) -> None:
        self.roles[role.role_id] = role

    def list_roles(self, domain: Optional[EngineeringDomain] = None, department_id: Optional[str] = None) -> List[EngineeringRole]:
        items = list(self.roles.values())
        if domain:
            items = [r for r in items if r.domain == domain]
        if department_id:
            items = [r for r in items if r.department_id == department_id]
        return items

    def filter_roles(self, skill: Optional[str] = None, technology: Optional[str] = None) -> List[EngineeringRole]:
        results = list(self.roles.values())
        if skill:
            sk = skill.lower()
            results = [r for r in results if any(sk in s.lower() for s in r.required_skills)]
        if technology:
            tk = technology.lower()
            results = [r for r in results if any(tk in t.lower() for t in r.technologies)]
        return results

    def resolve_dependencies(self, role_id: str) -> List[str]:
        role = self.get_role(role_id)
        return list(role.role_dependencies) if role else []

    def match_role_for_task(self, task_description: str) -> str:
        """Select best matching workforce worker for an engineering task."""
        t = task_description.lower()
        if any(k in t for k in ["threat", "security", "vulnerability", "authn", "authz", "jwt", "owasp"]):
            return "security-engineer"
        elif any(k in t for k in ["test", "verification", "pytest", "spec", "assert", "coverage"]):
            return "automation-test-engineer"
        elif any(k in t for k in ["database", "migration", "schema", "sql", "postgres", "sqlite", "table"]):
            return "database-engineer"
        elif any(k in t for k in ["ui", "frontend", "css", "component", "react", "html", "tailwind"]):
            return "frontend-engineer"
        elif any(k in t for k in ["api", "route", "endpoint", "backend", "controller", "fastapi"]):
            return "backend-engineer"
        elif any(k in t for k in ["architecture", "adr", "c4", "system design", "capacity"]):
            return "principal-architect"
        elif any(k in t for k in ["docker", "deploy", "kubernetes", "ci/cd", "infra"]):
            return "devops-engineer"
        return "principal-architect"
