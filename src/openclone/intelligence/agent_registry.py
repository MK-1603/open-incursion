"""OpenClone Universal AgentRegistry for specialized engineering agents, collaboration, and delegation."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


class AgentTier(str, Enum):
    ORCHESTRATOR = "orchestrator"
    SPECIALIST = "specialist"
    VERIFIER = "verifier"
    AUDITOR = "auditor"


class AgentStatus(str, Enum):
    IDLE = "IDLE"
    ASSIGNED = "ASSIGNED"
    EXECUTING = "EXECUTING"
    AWAITING_INPUT = "AWAITING_INPUT"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class AgentDescriptor:
    """Specification of a specialized engineering agent."""
    id: str
    name: str
    department: str
    tier: AgentTier
    role_description: str
    capabilities: List[str] = field(default_factory=list)
    primary_skills: List[str] = field(default_factory=list)
    secondary_skills: List[str] = field(default_factory=list)
    allowed_tools: List[str] = field(default_factory=list)
    supported_adapters: List[str] = field(default_factory=lambda: ["antigravity", "claude-code", "codex", "chatgpt"])
    prompt_path: Optional[str] = None
    status: AgentStatus = AgentStatus.IDLE
    current_task: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    supported_roles: List[str] = field(default_factory=list)
    supported_technologies: List[str] = field(default_factory=list)
    execution_permissions: List[str] = field(default_factory=lambda: ["read", "analyze"])
    input_requirements: List[str] = field(default_factory=list)
    output_requirements: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    validation_requirements: List[str] = field(default_factory=lambda: ["independent_verification"])
    escalation_conditions: List[str] = field(default_factory=lambda: ["low_confidence", "security_boundary_breach", "missing_tool"])


class AgentRegistry:
    """Central registry tracking specialized engineering agents across all 20 departments."""

    def __init__(self):
        self._agents: Dict[str, AgentDescriptor] = {}
        self._populate_canonical_agents()

    def register(self, agent: AgentDescriptor) -> None:
        self._agents[agent.id] = agent

    def get(self, agent_id: str) -> Optional[AgentDescriptor]:
        return self._agents.get(agent_id)

    def list_all(self, department: Optional[str] = None) -> List[AgentDescriptor]:
        agents = list(self._agents.values())
        if department:
            agents = [a for a in agents if a.department.lower() == department.lower()]
        return sorted(agents, key=lambda a: a.id)

    def find_by_capability(self, capability: str) -> List[AgentDescriptor]:
        """Find agents providing a specific capability."""
        cap_lower = capability.lower()
        matches = []
        for a in self._agents.values():
            if any(cap_lower in c.lower() for c in a.capabilities):
                matches.append(a)
        return matches

    def assign_task(self, agent_id: str, task_description: str) -> bool:
        """Assign a task and transition agent to ASSIGNED status."""
        agent = self.get(agent_id)
        if not agent:
            return False
        agent.status = AgentStatus.ASSIGNED
        agent.current_task = task_description
        return True

    def complete_task(self, agent_id: str) -> bool:
        agent = self.get(agent_id)
        if not agent:
            return False
        agent.status = AgentStatus.COMPLETED
        agent.current_task = None
        return True

    def _populate_canonical_agents(self) -> None:
        canonical_agents = [
            AgentDescriptor(
                id="agent-project-intelligence-architect",
                name="Project Intelligence Architect",
                department="Software Architecture",
                tier=AgentTier.ORCHESTRATOR,
                role_description="Sovereign master orchestrator coordinating intelligence, sets A-D, UI ecosystem governance, and approvals.",
                capabilities=["requirements_refinement", "system_decomposition", "sets_a_to_d_synthesis", "ui_ecosystem_architecture_review"],
                primary_skills=["skill-architecture-design", "skill-ponytail-discipline"],
                secondary_skills=["skill-ui-ecosystem-intelligence"],
                allowed_tools=["tool-git", "tool-openclone-mcp"],
            ),
            AgentDescriptor(
                id="agent-frontend-craftsman",
                name="Frontend Craftsman & UI Engineer",
                department="Frontend Engineering",
                tier=AgentTier.SPECIALIST,
                role_description="Builds high-craft, deliberate frontend user interfaces via centralized UI Intelligence strictly avoiding AI slop.",
                capabilities=["component_crafting", "responsive_layout", "accessible_forms", "tactile_motion", "ui_ecosystem_integration"],
                primary_skills=["skill-hallmark-frontend", "skill-taste-intelligence", "skill-ui-ecosystem-intelligence"],
                allowed_tools=["tool-openclone-mcp"],
            ),
            AgentDescriptor(
                id="agent-uiux-auditor",
                name="UI/UX Quality & Taste Auditor",
                department="UI/UX Engineering",
                tier=AgentTier.AUDITOR,
                role_description="Audits visual hierarchy, spacing, contrast, WCAG AAA compliance, UI previews, and design tokens.",
                capabilities=["design_audit", "contrast_testing", "token_verification", "spacing_calibration", "ui_preview_comparison"],
                primary_skills=["skill-impeccable-uiux", "skill-taste-intelligence"],
                secondary_skills=["skill-ui-ecosystem-intelligence"],
                allowed_tools=["tool-openclone-mcp"],
            ),
            AgentDescriptor(
                id="agent-backend-architect",
                name="Backend & Distributed Systems Architect",
                department="Backend Engineering",
                tier=AgentTier.SPECIALIST,
                role_description="Designs robust APIs, database models, caching strategies, and event architectures.",
                capabilities=["api_design", "database_modeling", "idempotency", "rate_limiting"],
                primary_skills=["skill-architecture-design"],
                allowed_tools=["tool-openclone-mcp", "tool-python"],
            ),
            AgentDescriptor(
                id="agent-ml-engineer",
                name="Machine Learning & Deep Learning Specialist",
                department="Machine Learning Engineering",
                tier=AgentTier.SPECIALIST,
                role_description="Evaluates, trains, and integrates ML algorithms from linear models to Transformers.",
                capabilities=["model_selection", "feature_engineering", "hyperparameter_tuning", "inference_optimization"],
                primary_skills=["skill-machine-learning-intelligence"],
                allowed_tools=["tool-python", "tool-openclone-mcp"],
            ),
            AgentDescriptor(
                id="agent-codebase-intelligence",
                name="Codebase Knowledge & AST Analyst",
                department="Codebase Intelligence",
                tier=AgentTier.SPECIALIST,
                role_description="Indexes ASTs, builds dependency graphs, and runs change impact analysis.",
                capabilities=["ast_parsing", "graph_construction", "impact_analysis", "dead_code_detection"],
                primary_skills=["skill-graphify-knowledge-graph"],
                allowed_tools=["tool-graphify-engine", "tool-openclone-mcp"],
            ),
            AgentDescriptor(
                id="agent-research-intelligence",
                name="Research & Web Intelligence Analyst",
                department="Research Intelligence",
                tier=AgentTier.SPECIALIST,
                role_description="Extracts recent technical trends and scrapes verified documentation sources.",
                capabilities=["recency_search", "developer_sentiment_analysis", "resilient_scraping"],
                primary_skills=["skill-last30days-research", "skill-scrapling-web-intelligence"],
                allowed_tools=["tool-scrapling-crawler", "tool-openclone-mcp"],
            ),
            AgentDescriptor(
                id="agent-reverse-engineer",
                name="Controlled Reverse Engineering Specialist",
                department="Reverse Engineering",
                tier=AgentTier.SPECIALIST,
                role_description="Performs authorized static and runtime analysis of software components.",
                capabilities=["binary_inspection", "runtime_tracing", "security_boundary_audit"],
                primary_skills=["skill-rea-reverse-engineering"],
                allowed_tools=["tool-rea-disassembler", "tool-openclone-mcp"],
            ),
            AgentDescriptor(
                id="agent-technical-writer",
                name="Documentation & Visual Architect",
                department="Technical Documentation",
                tier=AgentTier.SPECIALIST,
                role_description="Authors clear, humanized prose specifications and Mermaid technical diagrams.",
                capabilities=["natural_documentation", "architecture_diagrams", "spec_standardization"],
                primary_skills=["skill-humanizer-docs", "skill-diagram-design"],
                allowed_tools=["tool-mermaid-cli", "tool-openclone-mcp"],
            ),
            AgentDescriptor(
                id="agent-independent-verifier",
                name="Independent Verification Lead (Goldfish)",
                department="Quality Assurance",
                tier=AgentTier.VERIFIER,
                role_description="Validates disk evidence, UI security/license scans, and test outputs without confirmation bias.",
                capabilities=["zero_speculation_audit", "test_execution_verification", "tamper_proof_checks", "ui_security_license_gate"],
                primary_skills=["skill-ponytail-discipline"],
                secondary_skills=["skill-ui-ecosystem-intelligence"],
                allowed_tools=["tool-git", "tool-python", "tool-openclone-mcp"],
            ),
        ]
        for a in canonical_agents:
            self.register(a)

        specialist_additions = [
            AgentDescriptor(
                id="agent-database-architect",
                name="Database & Data Platform Agent",
                department="Database Engineering",
                tier=AgentTier.SPECIALIST,
                role_description="Models ACID schemas, migrations, indexes, RLS policies, and vector stores.",
                capabilities=["database_modeling", "zero_downtime_migrations", "query_optimization", "vector_indexing"],
                primary_skills=["database-engineering", "multi-tenant-engineering"],
                allowed_tools=["tool-python", "tool-git"],
                supported_roles=["database-engineer", "database-administrator", "data-architect", "data-engineer", "analytics-engineer"],
                supported_technologies=["PostgreSQL", "SQL", "MySQL", "MongoDB", "Redis", "SQLite", "Vector Databases"],
                execution_permissions=["read", "schema_inspect", "migration_propose"],
            ),
            AgentDescriptor(
                id="agent-ai-systems",
                name="AI, LLM & Agent Systems Agent",
                department="AI Engineering",
                tier=AgentTier.SPECIALIST,
                role_description="Engineers LLM routing, RAG pipelines, structured outputs, and bounded agent workflows.",
                capabilities=["llm_orchestration", "rag_pipelines", "agent_design", "ai_evals"],
                primary_skills=["ai-engineering", "agent-engineering", "loop-engineering"],
                allowed_tools=["tool-python", "tool-pytest", "tool-ralph-loop"],
                supported_roles=["ai-engineer", "llm-engineer", "ai-agent-engineer", "rag-engineer", "ai-automation-engineer", "ai-research-engineer", "machine-learning-engineer", "mlops-engineer"],
                supported_technologies=["Python", "Large Language Models", "Embeddings", "Retrieval-Augmented Generation", "Agent Architectures", "Model Evaluation"],
                execution_permissions=["read", "write", "execute_sandboxed"],
            ),
            AgentDescriptor(
                id="agent-platform-devops",
                name="Platform, Cloud & Observability Agent",
                department="DevOps & SRE",
                tier=AgentTier.SPECIALIST,
                role_description="Designs CI/CD, containers, cloud topology, observability, monitoring, and SRE resilience.",
                capabilities=["ci_cd", "containerization", "cloud_deployment", "observability", "sre_resilience"],
                primary_skills=["reliability-engineering", "backend-observability-engineering", "harness-engineering"],
                allowed_tools=["tool-git", "tool-python", "tool-npm"],
                supported_roles=["platform-engineer", "devops-engineer", "cloud-engineer", "infrastructure-engineer", "site-reliability-engineer", "observability-engineer", "monitoring-engineer", "release-engineer", "build-engineer", "performance-engineer", "resilience-engineer"],
                supported_technologies=["Docker", "Kubernetes", "Terraform", "AWS", "Azure", "Google Cloud", "Vercel", "Redis"],
                execution_permissions=["read", "config_propose", "deploy_requires_approval"],
            ),
            AgentDescriptor(
                id="agent-security-architect",
                name="Security & DevSecOps Agent",
                department="Security Engineering",
                tier=AgentTier.AUDITOR,
                role_description="Audits AppSec, IAM, STRIDE threat models, secret redaction, and harness isolation.",
                capabilities=["stride_modeling", "appsec_audit", "iam_review", "harness_policy"],
                primary_skills=["saas-security-baseline", "harness-engineering"],
                allowed_tools=["tool-python", "tool-git"],
                supported_roles=["security-engineer", "application-security-engineer", "product-security-engineer", "cloud-security-engineer", "devsecops-engineer", "iam-engineer", "security-test-engineer"],
                supported_technologies=["Python", "TypeScript", "PostgreSQL", "Docker", "Kubernetes"],
                execution_permissions=["read", "security_audit"],
            ),
            AgentDescriptor(
                id="agent-qa-automation",
                name="QA, Testing & Loop Repair Agent",
                department="Quality Assurance",
                tier=AgentTier.SPECIALIST,
                role_description="Executes unit, integration, regression, and bounded loop verification runs.",
                capabilities=["unit_testing", "integration_testing", "loop_repair", "regression_suite"],
                primary_skills=["loop-engineering", "harness-engineering"],
                allowed_tools=["tool-python", "tool-pytest", "tool-ralph-loop", "tool-npm"],
                supported_roles=["qa-engineer", "sdet", "automation-test-engineer", "performance-test-engineer", "reliability-test-engineer"],
                supported_technologies=["Python", "TypeScript"],
                execution_permissions=["read", "test", "repair_sandboxed"],
            ),
        ]
        # Attach supported_roles to original agents cleanly too
        base_role_map = {
            "agent-project-intelligence-architect": (["principal-architect", "software-architect", "solutions-architect", "enterprise-architect", "systems-architect", "product-manager", "technical-product-manager"], ["Markdown", "Python"]),
            "agent-frontend-craftsman": (["frontend-engineer", "ui-engineer", "ux-engineer", "full-stack-engineer", "product-engineer"], ["TypeScript", "JavaScript", "React", "Next.js", "Vue", "Angular", "Svelte", "HTML", "CSS"]),
            "agent-uiux-auditor": (["ui-ux-designer", "design-systems-engineer", "interaction-designer", "ui-engineer"], ["CSS", "HTML", "React"]),
            "agent-backend-architect": (["backend-engineer", "api-engineer", "software-engineer", "senior-software-engineer", "staff-software-engineer", "distributed-systems-engineer", "integration-engineer", "full-stack-engineer"], ["Python", "Node.js", "Express.js", "FastAPI", "Django", "NestJS", "Spring Boot", "Go", "Rust", "Java", "C#", "Redis"]),
            "agent-reverse-engineer": (["reverse-engineer", "security-engineer"], ["Python", "SQL", "TypeScript"]),
            "agent-technical-writer": (["technical-writer", "documentation-engineer", "developer-advocate", "technical-enablement-engineer"], ["Markdown", "HTML"]),
            "agent-independent-verifier": (["independent-verifier", "qa-engineer", "sdet", "site-reliability-engineer"], ["Python", "TypeScript"]),
        }
        for existing in self._agents.values():
            if existing.id in base_role_map:
                roles, techs = base_role_map[existing.id]
                existing.supported_roles = roles
                existing.supported_technologies = techs
        for ag in specialist_additions:
            self.register(ag)
        self.register(
            AgentDescriptor(
                id="git-agent",
                name="OpenClone Git Agent",
                department="devops",
                tier=AgentTier.SPECIALIST,
                role_description="Manages Git repository inspection, branch lifecycle, code review, pre-commit validation, commits, push/pull, conflicts, and releases.",
                capabilities=["git_inspection", "branch_management", "code_review", "pre_commit_validation", "commit_management", "release_engineering"],
                primary_skills=["devops-cicd", "security-audit", "code-review"],
                allowed_tools=["git", "pytest", "scan_secrets"],
                supported_roles=["devops-engineer", "release-engineer", "software-engineer"],
                supported_technologies=["Git", "Python", "TypeScript"],
                execution_permissions=["read", "analyze", "git_approval_gated"],
            )
        )

    def find_agents_for_role(self, role_id: str) -> List[AgentDescriptor]:
        rl = role_id.lower()
        return [
            a for a in self.list_all()
            if any(rl == r.lower() for r in a.supported_roles)
        ]

    def resolve_agents_for_roles(self, role_ids: List[str]) -> Dict[str, List[str]]:
        mapping: Dict[str, List[str]] = {}
        for rid in role_ids:
            matches = [a.id for a in self.find_agents_for_role(rid)]
            mapping[rid] = matches
        return mapping
