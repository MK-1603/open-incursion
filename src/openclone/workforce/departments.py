"""OpenClone 20 Engineering Departments Registry & Operational Contracts.

Defines responsibilities, required skills, available tools, specialized agents,
supported tasks, dependencies, input/output contracts, and quality standards for all 20 departments.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class DepartmentTier(str, Enum):
    STRATEGIC = "strategic"
    CORE_ENGINEERING = "core_engineering"
    OPERATIONAL = "operational"
    GOVERNANCE = "governance"


@dataclass
class DepartmentContract:
    """Standardized input/output contract and quality bar for an engineering department."""
    department_id: str
    name: str
    tier: DepartmentTier
    responsibilities: List[str]
    required_skills: List[str]
    available_tools: List[str]
    specialized_agents: List[str]
    supported_tasks: List[str]
    dependencies: List[str]
    input_contract: Dict[str, str]
    output_contract: Dict[str, str]
    quality_standards: List[str]
    description: str = ""
    specializations: List[str] = field(default_factory=list)
    associated_roles: List[str] = field(default_factory=list)
    associated_technologies: List[str] = field(default_factory=list)
    collaboration_relationships: List[str] = field(default_factory=list)
    expected_deliverables: List[str] = field(default_factory=list)
    verification_requirements: List[str] = field(default_factory=list)
    version: str = "2.2.0"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "department_id": self.department_id,
            "name": self.name,
            "description": self.description,
            "tier": self.tier.value,
            "responsibilities": self.responsibilities,
            "specializations": self.specializations,
            "associated_roles": self.associated_roles,
            "required_skills": self.required_skills,
            "associated_technologies": self.associated_technologies,
            "available_tools": self.available_tools,
            "specialized_agents": self.specialized_agents,
            "supported_tasks": self.supported_tasks,
            "dependencies": self.dependencies,
            "collaboration_relationships": self.collaboration_relationships,
            "input_contract": self.input_contract,
            "output_contract": self.output_contract,
            "expected_deliverables": self.expected_deliverables,
            "verification_requirements": self.verification_requirements,
            "quality_standards": self.quality_standards,
            "version": self.version,
        }


class DepartmentRegistry:
    """Central registry maintaining all 20 specialized engineering departments."""

    def __init__(self):
        self._departments: Dict[str, DepartmentContract] = {}
        self._populate_all_20_departments()

    def register(self, dept: DepartmentContract) -> None:
        self._departments[dept.department_id] = dept

    def get(self, dept_id: str) -> Optional[DepartmentContract]:
        return self._departments.get(dept_id.lower())

    def list_all(self, tier: Optional[DepartmentTier] = None) -> List[DepartmentContract]:
        items = list(self._departments.values())
        if tier:
            items = [d for d in items if d.tier == tier]
        return sorted(items, key=lambda d: d.department_id)

    def _populate_all_20_departments(self) -> None:
        departments = [
            # 1. Software Architecture
            DepartmentContract(
                department_id="software-architecture",
                name="Software Architecture",
                tier=DepartmentTier.STRATEGIC,
                responsibilities=["System decomposition", "Boundary definition", "ADR authoring", "Modular monolith design"],
                required_skills=["skill-architecture-design", "skill-ponytail-discipline"],
                available_tools=["tool-openclone-mcp", "tool-git"],
                specialized_agents=["agent-project-intelligence-architect", "agent-principal-architect"],
                supported_tasks=["design_system_topology", "evaluate_coupling", "author_adr"],
                dependencies=[],
                input_contract={"requirements": "PRD / Business Requirements Document", "scale": "Throughput and latency targets"},
                output_contract={"architecture_spec": "Architecture Decision Record and component topology"},
                quality_standards=["ISO/IEC/IEEE 42010 compliance", "Zero circular package dependencies"],
            ),
            # 2. Foundation Engineering
            DepartmentContract(
                department_id="foundation-engineering",
                name="Foundation Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["Core abstractions", "Shared utilities", "SDK frameworks", "Type definitions"],
                required_skills=["skill-ponytail-discipline"],
                available_tools=["tool-python", "tool-git"],
                specialized_agents=["agent-backend-architect"],
                supported_tasks=["build_core_runtime", "scaffold_contracts", "standardize_types"],
                dependencies=["software-architecture"],
                input_contract={"architecture_spec": "Verified component interfaces"},
                output_contract={"core_library": "Zero-dependency foundational package"},
                quality_standards=["100% type coverage", "Zero external non-standard dependencies"],
            ),
            # 3. Frontend Engineering
            DepartmentContract(
                department_id="frontend-engineering",
                name="Frontend Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["High-craft UI components", "State management", "Client routing", "Accessibility"],
                required_skills=["skill-hallmark-frontend", "skill-taste-intelligence"],
                available_tools=["tool-openclone-mcp"],
                specialized_agents=["agent-frontend-craftsman"],
                supported_tasks=["build_components", "integrate_client_state", "implement_responsive_views"],
                dependencies=["software-architecture", "uiux-engineering"],
                input_contract={"ui_spec": "Design tokens, wireframes, and component contracts"},
                output_contract={"frontend_bundle": "Verified accessible client application"},
                quality_standards=["Strict NO AI SLOP rule", "Lighthouse Performance > 90", "WCAG 2.1 AA+"],
            ),
            # 4. Backend Engineering
            DepartmentContract(
                department_id="backend-engineering",
                name="Backend Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["API gateways", "Microservices", "Business logic execution", "Concurrency control"],
                required_skills=["skill-architecture-design"],
                available_tools=["tool-python", "tool-openclone-mcp"],
                specialized_agents=["agent-backend-architect"],
                supported_tasks=["build_rest_endpoints", "implement_concurrency", "rate_limiting"],
                dependencies=["software-architecture", "database-engineering"],
                input_contract={"api_spec": "OpenAPI / REST contract"},
                output_contract={"backend_service": "Production-ready backend handlers with middleware"},
                quality_standards=["Sub-50ms p95 latency", "Strict idempotency on mutating operations"],
            ),
            # 5. Database Engineering
            DepartmentContract(
                department_id="database-engineering",
                name="Database Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["Schema design", "Zero-downtime migrations", "Indexing strategies", "ACID guarantees"],
                required_skills=["skill-architecture-design"],
                available_tools=["tool-python"],
                specialized_agents=["agent-backend-architect"],
                supported_tasks=["design_schema", "plan_migration", "optimize_queries"],
                dependencies=["software-architecture"],
                input_contract={"domain_entities": "Entity relationship specification"},
                output_contract={"migration_scripts": "Expand-and-contract migration files"},
                quality_standards=["Zero downtime schema migrations", "Index coverage on all query filters"],
            ),
            # 6. Infrastructure Engineering
            DepartmentContract(
                department_id="infrastructure-engineering",
                name="Infrastructure Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["Cloud resource provisioning", "VPC topology", "DNS & TLS configuration", "Compute orchestration"],
                required_skills=["skill-architecture-design"],
                available_tools=["tool-git"],
                specialized_agents=["agent-project-intelligence-architect"],
                supported_tasks=["provision_cloud_resources", "configure_networking", "tls_setup"],
                dependencies=["software-architecture"],
                input_contract={"infra_requirements": "Capacity, latency, and geographic regions"},
                output_contract={"iac_manifests": "Terraform / CloudFormation / Docker configs"},
                quality_standards=["Immutable infrastructure", "Zero hardcoded credentials"],
            ),
            # 7. DevOps Engineering
            DepartmentContract(
                department_id="devops-engineering",
                name="DevOps Engineering",
                tier=DepartmentTier.OPERATIONAL,
                responsibilities=["CI/CD pipelines", "Release automation", "Artifact registry", "Environment promotion"],
                required_skills=["skill-ponytail-discipline"],
                available_tools=["tool-git"],
                specialized_agents=["agent-project-intelligence-architect"],
                supported_tasks=["build_ci_pipeline", "configure_automated_tests", "release_promotion"],
                dependencies=["infrastructure-engineering"],
                input_contract={"test_and_build_scripts": "Harness verification commands"},
                output_contract={"pipeline_workflows": "GitHub Actions / GitLab CI workflow definitions"},
                quality_standards=["Fast feedback (< 5 min build)", "Deterministic reproducible environments"],
            ),
            # 8. Security Engineering
            DepartmentContract(
                department_id="security-engineering",
                name="Security Engineering",
                tier=DepartmentTier.GOVERNANCE,
                responsibilities=["STRIDE threat modeling", "Secret redaction", "Vulnerability scanning", "Zero-trust boundaries"],
                required_skills=["skill-ponytail-discipline"],
                available_tools=["tool-openclone-mcp"],
                specialized_agents=["agent-independent-verifier"],
                supported_tasks=["threat_model", "audit_secrets", "enforce_authz"],
                dependencies=[],
                input_contract={"architecture_and_code": "System architecture and source repository"},
                output_contract={"security_audit_report": "Cryptographic approval digest & vulnerability score"},
                quality_standards=["Zero high/critical vulnerabilities", "Strict single-use nonce consumption"],
            ),
            # 9. AI Engineering
            DepartmentContract(
                department_id="ai-engineering",
                name="AI Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["Prompt architecture", "Multi-agent orchestration", "RAG pipelines", "Tool use protocols"],
                required_skills=["skill-architecture-design"],
                available_tools=["tool-openclone-mcp"],
                specialized_agents=["agent-project-intelligence-architect"],
                supported_tasks=["design_agent_roles", "build_rag_pipeline", "orchestrate_workflows"],
                dependencies=["software-architecture"],
                input_contract={"task_objectives": "Agent delegation and coordination mandate"},
                output_contract={"agent_manifests": "System prompts and tool dispatch specifications"},
                quality_standards=["Deterministic guardrails", "Zero hallucination tolerance"],
            ),
            # 10. Machine Learning Engineering
            DepartmentContract(
                department_id="ml-engineering",
                name="Machine Learning Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["Algorithm selection", "Feature pipelines", "Model training", "Mathematical validation"],
                required_skills=["skill-machine-learning-intelligence"],
                available_tools=["tool-python", "tool-openclone-mcp"],
                specialized_agents=["agent-ml-engineer"],
                supported_tasks=["select_model", "train_eval_pipeline", "feature_engineering"],
                dependencies=["data-engineering"],
                input_contract={"dataset_and_objective": "Data profile and target metric"},
                output_contract={"trained_model_pipeline": "Model artifact with evaluation scorecard"},
                quality_standards=["Cross-validation score > baseline", "Statistically validated metrics"],
            ),
            # 11. Data Engineering
            DepartmentContract(
                department_id="data-engineering",
                name="Data Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["ETL / ELT pipelines", "Data lakes & warehouses", "Schema mapping", "Stream processing"],
                required_skills=["skill-architecture-design"],
                available_tools=["tool-python"],
                specialized_agents=["agent-backend-architect"],
                supported_tasks=["build_etl_pipeline", "data_cleaning", "schema_mapping"],
                dependencies=["database-engineering"],
                input_contract={"raw_data_sources": "Unstructured/structured data streams"},
                output_contract={"clean_data_pipeline": "Normalized and validated analytics tables"},
                quality_standards=["Zero data loss guarantee", "Idempotent pipeline replays"],
            ),
            # 12. MLOps
            DepartmentContract(
                department_id="mlops",
                name="MLOps",
                tier=DepartmentTier.OPERATIONAL,
                responsibilities=["Model serving", "Drift monitoring", "Feature store management", "Quantization & optimization"],
                required_skills=["skill-machine-learning-intelligence"],
                available_tools=["tool-python"],
                specialized_agents=["agent-ml-engineer"],
                supported_tasks=["deploy_model_endpoint", "monitor_drift", "quantize_weights"],
                dependencies=["ml-engineering", "devops-engineering"],
                input_contract={"model_artifact": "Exported ONNX / TorchScript / Pickle model"},
                output_contract={"serving_endpoint": "Low-latency inference server with health check"},
                quality_standards=["P99 inference latency < 20ms", "Continuous data drift monitoring"],
            ),
            # 13. UI/UX Engineering
            DepartmentContract(
                department_id="uiux-engineering",
                name="UI/UX Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["Taste token generation", "Typography scales", "Tactile spring physics", "Design audits"],
                required_skills=["skill-taste-intelligence", "skill-impeccable-uiux"],
                available_tools=["tool-openclone-mcp"],
                specialized_agents=["agent-uiux-auditor"],
                supported_tasks=["generate_design_tokens", "audit_spacing", "calibrate_contrast"],
                dependencies=[],
                input_contract={"brand_archetype": "Style identity and target persona"},
                output_contract={"design_system": "CSS tokens, motion curves, and typography scales"},
                quality_standards=["4px/8px harmonic grid", "WCAG AAA contrast adherence", "60fps tactile springs"],
            ),
            # 14. Product Management
            DepartmentContract(
                department_id="product-management",
                name="Product Management",
                tier=DepartmentTier.STRATEGIC,
                responsibilities=["Requirements elicitation", "Sets A-D feature synthesis", "MVP scoping", "Moat definition"],
                required_skills=["skill-architecture-design"],
                available_tools=["tool-openclone-mcp"],
                specialized_agents=["agent-project-intelligence-architect"],
                supported_tasks=["synthesize_sets_a_to_d", "scope_mvp", "prioritize_roadmap"],
                dependencies=[],
                input_contract={"user_vision": "Raw problem statement and target audience"},
                output_contract={"product_blueprint": "Comprehensive PRD and MVP dependency graph"},
                quality_standards=["Zero circular dependencies in MVP", "Verified market differentiation"],
            ),
            # 15. Quality Assurance
            DepartmentContract(
                department_id="quality-assurance",
                name="Quality Assurance",
                tier=DepartmentTier.GOVERNANCE,
                responsibilities=["Unit testing", "Integration testing", "Goldfish verifier audits", "Zero-speculation enforcement"],
                required_skills=["skill-ponytail-discipline"],
                available_tools=["tool-python", "tool-git"],
                specialized_agents=["agent-independent-verifier"],
                supported_tasks=["execute_test_suite", "verify_release_gates", "audit_evidence"],
                dependencies=[],
                input_contract={"code_and_tests": "Repository working tree and test harness"},
                output_contract={"verification_certificate": "100% test execution log and proof"},
                quality_standards=["Rule 1: No Speculative Success", "100% test pass rate required"],
            ),
            # 16. Technical Documentation
            DepartmentContract(
                department_id="technical-documentation",
                name="Technical Documentation",
                tier=DepartmentTier.OPERATIONAL,
                responsibilities=["Natural prose documentation", "API documentation", "Developer onboarding guides", "Release notes"],
                required_skills=["skill-humanizer-docs"],
                available_tools=["tool-openclone-mcp"],
                specialized_agents=["agent-technical-writer"],
                supported_tasks=["humanize_docs", "author_readme", "generate_api_reference"],
                dependencies=["software-architecture"],
                input_contract={"technical_specs": "Architecture docs and code comments"},
                output_contract={"humanized_documentation": "Cadence-balanced, professional markdown guides"},
                quality_standards=["Zero robotic AI cliches", "High prose cadence score (> 0.8)"],
            ),
            # 17. Reverse Engineering
            DepartmentContract(
                department_id="reverse-engineering",
                name="Reverse Engineering",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["Decompilation inspection", "Symbol discovery", "Runtime protocol analysis", "Controlled boundary audit"],
                required_skills=["skill-rea-reverse-engineering"],
                available_tools=["tool-rea-disassembler"],
                specialized_agents=["agent-reverse-engineer"],
                supported_tasks=["inspect_binary", "recover_symbols", "map_network_calls"],
                dependencies=[],
                input_contract={"target_artifact": "Binary / bytecode and cryptographic authorization digest"},
                output_contract={"re_analysis_report": "Symbol table and control flow topology"},
                quality_standards=["Sandbox containment", "Mandatory human approval digest verification"],
            ),
            # 18. Research Intelligence
            DepartmentContract(
                department_id="research-intelligence",
                name="Research Intelligence",
                tier=DepartmentTier.STRATEGIC,
                responsibilities=["Community consensus research", "Recent tech shifts (Last 30 Days)", "Web scraping", "Evidence tracking"],
                required_skills=["skill-last30days-research", "skill-scrapling-web-intelligence"],
                available_tools=["tool-scrapling-crawler", "tool-openclone-mcp"],
                specialized_agents=["agent-research-intelligence"],
                supported_tasks=["research_recent_trends", "scrape_documentation", "evaluate_libraries"],
                dependencies=[],
                input_contract={"research_query": "Technology query and domain bounds"},
                output_contract={"research_report": "Cited evidence report with verified timestamps"},
                quality_standards=["Zero fabricated citations", "Strict domain allowlist enforcement"],
            ),
            # 19. Codebase Intelligence
            DepartmentContract(
                department_id="codebase-intelligence",
                name="Codebase Intelligence",
                tier=DepartmentTier.CORE_ENGINEERING,
                responsibilities=["AST parsing", "Dependency graph indexing", "Change impact analysis", "Project-aware retrieval"],
                required_skills=["skill-graphify-knowledge-graph"],
                available_tools=["tool-graphify-engine", "tool-openclone-mcp"],
                specialized_agents=["agent-codebase-intelligence"],
                supported_tasks=["index_codebase", "query_ast_graph", "assess_change_impact"],
                dependencies=[],
                input_contract={"workspace_root": "Path to software project"},
                output_contract={"knowledge_graph": "Indexed nodes, call edges, and cluster maps"},
                quality_standards=["Incremental indexing cache", "Zero full-rebuilds on minor edits"],
            ),
            # 20. Technical Visualization
            DepartmentContract(
                department_id="technical-visualization",
                name="Technical Visualization",
                tier=DepartmentTier.OPERATIONAL,
                responsibilities=["Mermaid diagrams", "Architecture diagrams", "Sequence diagrams", "Database ER visuals"],
                required_skills=["skill-diagram-design"],
                available_tools=["tool-mermaid-cli", "tool-openclone-mcp"],
                specialized_agents=["agent-technical-writer"],
                supported_tasks=["render_architecture_diagram", "generate_sequence_flow", "render_er_diagram"],
                dependencies=["software-architecture"],
                input_contract={"diagram_spec": "Entities, connections, and subsystem groupings"},
                output_contract={"visual_diagram": "Syntax-verified Mermaid and ASCII fallback code"},
                quality_standards=["100% syntax validity in Mermaid CLI", "Dark luxury color styling"],
            ),
        ]

        for d in departments:
            self.register(d)
        self._enrich_department_metadata()

    def _enrich_department_metadata(self) -> None:
        """Populate default descriptions, specializations, roles, tech, collaboration, and deliverables."""
        dept_enrichments: Dict[str, Dict[str, Any]] = {
            "software-architecture": {
                "roles": ["software-architect", "solutions-architect", "enterprise-architect", "systems-architect", "principal-architect"],
                "tech": ["Python", "TypeScript", "Docker", "PostgreSQL"],
                "collab": ["backend-engineering", "frontend-engineering", "security-engineering", "database-engineering"],
            },
            "frontend-engineering": {
                "roles": ["frontend-engineer", "ui-engineer", "ux-engineer", "design-systems-engineer", "full-stack-engineer"],
                "tech": ["TypeScript", "JavaScript", "React", "Next.js", "Vue", "Angular", "Svelte", "HTML", "CSS"],
                "collab": ["uiux-engineering", "backend-engineering", "quality-assurance"],
            },
            "backend-engineering": {
                "roles": ["backend-engineer", "api-engineer", "software-engineer", "staff-software-engineer", "full-stack-engineer", "distributed-systems-engineer"],
                "tech": ["Python", "Node.js", "Express.js", "FastAPI", "Django", "NestJS", "Spring Boot", "Go", "Rust", "Java", "C#"],
                "collab": ["database-engineering", "frontend-engineering", "security-engineering", "devops-engineering"],
            },
            "database-engineering": {
                "roles": ["database-engineer", "database-administrator", "data-architect"],
                "tech": ["PostgreSQL", "MySQL", "MongoDB", "Redis", "SQLite", "SQL", "pgvector"],
                "collab": ["backend-engineering", "data-engineering", "ai-engineering"],
            },
            "infrastructure-engineering": {
                "roles": ["infrastructure-engineer", "cloud-engineer", "platform-engineer", "systems-engineer"],
                "tech": ["Docker", "Kubernetes", "Terraform", "AWS", "Azure", "Google Cloud"],
                "collab": ["devops-engineering", "security-engineering"],
            },
            "devops-engineering": {
                "roles": ["devops-engineer", "platform-engineer", "sre", "release-engineer", "build-engineer", "devex-engineer", "observability-engineer", "monitoring-engineer", "incident-response-engineer", "resilience-engineer"],
                "tech": ["Docker", "Kubernetes", "Terraform", "Vercel", "AWS", "Google Cloud"],
                "collab": ["infrastructure-engineering", "backend-engineering", "quality-assurance", "security-engineering"],
            },
            "security-engineering": {
                "roles": ["application-security-engineer", "product-security-engineer", "cloud-security-engineer", "devsecops-engineer", "security-architect", "iam-engineer", "security-engineer"],
                "tech": ["PostgreSQL", "Docker", "Kubernetes"],
                "collab": ["backend-engineering", "frontend-engineering", "devops-engineering", "quality-assurance"],
            },
            "ai-engineering": {
                "roles": ["ai-engineer", "llm-engineer", "ai-agent-engineer", "rag-engineer", "ai-automation-engineer", "ai-infrastructure-engineer"],
                "tech": ["Python", "Large Language Models", "Embeddings", "RAG", "Agent Architectures", "pgvector"],
                "collab": ["ml-engineering", "mlops", "backend-engineering", "database-engineering", "security-engineering"],
            },
            "ml-engineering": {
                "roles": ["machine-learning-engineer", "deep-learning-engineer", "ai-research-engineer"],
                "tech": ["Python", "Model Evaluation", "Fine-Tuning"],
                "collab": ["ai-engineering", "mlops", "data-engineering"],
            },
            "data-engineering": {
                "roles": ["data-engineer", "analytics-engineer", "data-platform-engineer", "data-quality-engineer"],
                "tech": ["Python", "SQL", "PostgreSQL", "Redis"],
                "collab": ["database-engineering", "ai-engineering", "ml-engineering"],
            },
            "mlops": {
                "roles": ["mlops-engineer", "ai-infrastructure-engineer", "performance-engineer"],
                "tech": ["Docker", "Kubernetes", "Model Serving", "Model Evaluation"],
                "collab": ["ai-engineering", "devops-engineering", "quality-assurance"],
            },
            "uiux-engineering": {
                "roles": ["ui-ux-designer", "ui-engineer", "ux-engineer", "design-systems-engineer", "interaction-designer", "product-engineer"],
                "tech": ["CSS", "HTML", "React", "Next.js", "TypeScript"],
                "collab": ["frontend-engineering", "product-management", "quality-assurance"],
            },
            "product-management": {
                "roles": ["product-manager", "technical-product-manager", "product-engineer"],
                "tech": [],
                "collab": ["software-architecture", "uiux-engineering", "quality-assurance"],
            },
            "quality-assurance": {
                "roles": ["qa-engineer", "sdet", "automation-test-engineer", "performance-test-engineer", "reliability-test-engineer", "security-test-engineer", "independent-verifier"],
                "tech": ["Python", "TypeScript"],
                "collab": ["frontend-engineering", "backend-engineering", "security-engineering", "devops-engineering"],
            },
            "technical-documentation": {
                "roles": ["technical-writer", "documentation-engineer", "developer-advocate", "technical-enablement-engineer"],
                "tech": ["HTML", "CSS"],
                "collab": ["software-architecture", "product-management", "frontend-engineering"],
            },
        }
        for dept_id, d in self._departments.items():
            info = dept_enrichments.get(dept_id, {})
            if not d.description:
                d.description = f"{d.name} department ({d.tier.value}) owning: {', '.join(d.responsibilities[:3])}."
            if not d.specializations:
                d.specializations = list(d.supported_tasks)
            if not d.associated_roles:
                d.associated_roles = list(info.get("roles", d.specialized_agents))
            if not d.associated_technologies:
                d.associated_technologies = list(info.get("tech", []))
            if not d.collaboration_relationships:
                d.collaboration_relationships = sorted(set(d.dependencies + info.get("collab", [])))
            if not d.expected_deliverables:
                d.expected_deliverables = list(d.output_contract.values())
            if not d.verification_requirements:
                d.verification_requirements = list(d.quality_standards)

    def classify(self, query: str) -> List[DepartmentContract]:
        """Identify departments relevant to an engineering requirement or task prompt."""
        q = query.lower()
        scored: List[tuple[int, DepartmentContract]] = []
        keyword_map: Dict[str, List[str]] = {
            "frontend-engineering": ["frontend", "ui", "react", "next", "vue", "angular", "svelte", "css", "html"],
            "backend-engineering": ["backend", "api", "rest", "graphql", "express", "fastapi", "django", "nestjs", "spring", "endpoint", "server"],
            "database-engineering": ["database", "sql", "postgres", "mysql", "mongo", "redis", "sqlite", "drizzle", "prisma", "schema", "migration"],
            "ai-engineering": ["ai", "llm", "agent", "rag", "embedding", "vector", "prompt", "mcp"],
            "ml-engineering": ["machine learning", "ml", "deep learning", "training", "classifier"],
            "mlops": ["mlops", "model serving", "eval", "drift"],
            "devops-engineering": ["deploy", "ci/cd", "devops", "observability", "monitoring", "sre", "release", "logging", "telemetry"],
            "infrastructure-engineering": ["infra", "docker", "kubernetes", "terraform", "aws", "azure", "gcp", "cloud"],
            "security-engineering": ["security", "auth", "authn", "authz", "rbac", "jwt", "owasp", "stride", "secret"],
            "quality-assurance": ["test", "qa", "verify", "pytest", "playwright", "regression"],
            "uiux-engineering": ["ux", "ui/ux", "design system", "floorplan", "typography", "accessibility"],
            "software-architecture": ["architecture", "design", "monolith", "microservice", "distributed"],
            "data-engineering": ["data pipeline", "etl", "analytics", "warehouse"],
            "technical-documentation": ["doc", "readme", "changelog", "guide"],
            "reverse-engineering": ["reverse", "brownfield", "existing codebase", "audit repo", "ast"],
        }
        for dept_id, dept in self._departments.items():
            score = sum(2 for kw in keyword_map.get(dept_id, []) if kw in q)
            text = f"{dept.name} {' '.join(dept.responsibilities)} {' '.join(dept.supported_tasks)} {' '.join(dept.associated_technologies)}".lower()
            score += sum(1 for tok in q.split() if len(tok) > 2 and tok in text)
            if score > 0:
                scored.append((score, dept))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [d for _, d in scored]

    def get_dependencies(self, dept_id: str) -> List[str]:
        dept = self.get(dept_id)
        return list(dept.dependencies) if dept else []

    def get_collaboration_graph(self) -> Dict[str, List[str]]:
        return {did: list(d.collaboration_relationships) for did, d in self._departments.items()}
