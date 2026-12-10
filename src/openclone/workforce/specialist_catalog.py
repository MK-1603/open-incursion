"""Specialized Agent Workforce Catalog (Phase 2: Departments A-J, 50 Logical Roles).

Supports lazy, on-demand dynamic instantiation into AgentRuntime without starting
all agents simultaneously. Every role defines purpose, system instructions, schemas,
tools, model config, permissions, execution limits, and success criteria.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

from src.openclone.harness.policy import PermissionType
from src.openclone.workforce.agent_runtime import AgentContract, AgentRuntime


@dataclass
class SpecialistTemplate:
    agent_id: str
    department_code: str  # A..J
    department_name: str
    name: str
    purpose: str
    system_instructions: str
    supported_tools: List[str]
    required_skills: List[str]
    model_tier: str = "standard"
    permissions: List[PermissionType] = field(default_factory=lambda: [PermissionType.READ])
    max_tokens: int = 16_000
    timeout_seconds: int = 120
    success_criteria: List[str] = field(default_factory=lambda: ["schema_valid", "evidence_recorded"])
    version: str = "1.0.0"

    def to_contract(self) -> AgentContract:
        return AgentContract(
            agent_id=self.agent_id,
            name=self.name,
            description=self.purpose,
            specialization=self.department_name,
            required_skills=list(self.required_skills),
            available_tools=list(self.supported_tools),
            input_schema={"type": "object", "required": ["task"], "properties": {"task": {"type": "string"}}},
            output_schema={"type": "object", "required": ["status", "result"]},
            permission_requirements=list(self.permissions),
            evaluation_criteria=list(self.success_criteria),
            version=self.version,
        )

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["permissions"] = [p.value for p in self.permissions]
        return d


DEPARTMENT_SPECS: List[tuple] = [
    # A. Research & Intelligence
    ("A", "Research & Intelligence", "research-agent", "Research Agent", "Conducts primary technical and domain research.", ["openclone-mcp"], ["reverse-engineering"]),
    ("A", "Research & Intelligence", "web-intelligence-agent", "Web Intelligence Agent", "Monitors official web sources and release feeds.", ["openclone-mcp"], ["universal-project-intelligence"]),
    ("A", "Research & Intelligence", "deep-research-agent", "Deep Research Agent", "Synthesizes multi-source architectural tradeoffs.", ["openclone-mcp"], ["system-design-engineering"]),
    ("A", "Research & Intelligence", "competitive-intelligence-agent", "Competitive Intelligence Agent", "Benchmarks alternatives and market gaps.", ["openclone-mcp"], ["product-discovery"]),
    ("A", "Research & Intelligence", "knowledge-management-agent", "Knowledge Management Agent", "Maintains versioned knowledge records and provenance.", ["openclone-mcp"], ["universal-project-intelligence"]),
    # B. Product & Business
    ("B", "Product & Business", "product-manager-agent", "Product Manager Agent", "Defines product vision, scope, and MVP slices.", ["openclone-mcp"], ["product-discovery"]),
    ("B", "Product & Business", "business-analyst-agent", "Business Analyst Agent", "Models business rules, workflows, and KPIs.", ["openclone-mcp"], ["requirements-engineering"]),
    ("B", "Product & Business", "startup-strategy-agent", "Startup Strategy Agent", "Evaluates differentiation, moats, and GTM risks.", ["openclone-mcp"], ["product-discovery"]),
    ("B", "Product & Business", "market-research-agent", "Market Research Agent", "Analyzes industry domains and user segments.", ["openclone-mcp"], ["product-discovery"]),
    ("B", "Product & Business", "project-manager-agent", "Project Manager Agent", "Tracks DAG milestones, budgets, and delivery gates.", ["openclone-mcp"], ["requirements-engineering"]),
    # C. Architecture & Development
    ("C", "Architecture & Development", "software-architect-agent", "Software Architect Agent", "Designs system topology, ADRs, and boundaries.", ["openclone-mcp"], ["architecture-design"]),
    ("C", "Architecture & Development", "frontend-developer-agent", "Frontend Developer Agent", "Builds accessible, responsive frontend interfaces.", ["npm", "pytest"], ["frontend-engineering"]),
    ("C", "Architecture & Development", "backend-developer-agent", "Backend Developer Agent", "Implements type-safe services and business logic.", ["python", "pytest"], ["backend-engineering"]),
    ("C", "Architecture & Development", "full-stack-developer-agent", "Full-Stack Developer Agent", "Delivers end-to-end vertical feature slices.", ["python", "npm", "pytest"], ["frontend-engineering", "backend-engineering"]),
    ("C", "Architecture & Development", "mobile-developer-agent", "Mobile Developer Agent", "Implements cross-platform mobile experiences.", ["flutter"], ["responsive-engineering"]),
    ("C", "Architecture & Development", "database-engineer-agent", "Database Engineer Agent", "Designs normalized schemas, indexes, and migrations.", ["sqlite", "pytest"], ["database-engineering"]),
    ("C", "Architecture & Development", "api-integration-agent", "API Integration Agent", "Builds OpenAPI/REST/GraphQL/webhook contracts.", ["python", "pytest"], ["api-engineering"]),
    ("C", "Architecture & Development", "code-refactoring-agent", "Code Refactoring Agent", "Reduces technical debt with minimal safe diffs.", ["python", "pytest"], ["reverse-engineering"]),
    # D. UI/UX & Creative
    ("D", "UI/UX & Creative", "ui-designer-agent", "UI Designer Agent", "Enforces anti-slop visual hierarchy and taste.", ["openclone-mcp"], ["taste-skill"]),
    ("D", "UI/UX & Creative", "ux-research-agent", "UX Research Agent", "Maps user journeys, edge states, and usability.", ["openclone-mcp"], ["ux-pro"]),
    ("D", "UI/UX & Creative", "ux-architect-agent", "UX Architect Agent", "Structures information architecture and navigation.", ["openclone-mcp"], ["ux-pro"]),
    ("D", "UI/UX & Creative", "design-system-agent", "Design System Agent", "Maintains semantic tokens and component primitives.", ["openclone-mcp"], ["design-system-engineering"]),
    ("D", "UI/UX & Creative", "accessibility-agent", "Accessibility Agent", "Audits WCAG 2.2 AA/AAA contrast and keyboard flows.", ["openclone-mcp"], ["accessibility-engineering"]),
    ("D", "UI/UX & Creative", "creative-agent", "Creative Agent", "Produces brand identity, motion, and SVG assets.", ["openclone-mcp"], ["motion-design"]),
    ("D", "UI/UX & Creative", "color-auditor-agent", "Color Auditor Agent", "Audits semantic color tokens, WCAG 2.2 AA contrast & CVD safety.", ["openclone-mcp"], ["design-system-engineering"]),
    ("D", "UI/UX & Creative", "typography-auditor-agent", "Typography Auditor Agent", "Audits fluid clamp() scales, tabular-nums & heading hierarchy.", ["openclone-mcp"], ["typography-standards"]),
    ("D", "UI/UX & Creative", "spacing-auditor-agent", "Spacing Auditor Agent", "Audits symmetric gutters, explicit grid gaps & spacing rhythm.", ["openclone-mcp"], ["ui-ux-engineering"]),
    ("D", "UI/UX & Creative", "icon-auditor-agent", "Icon Auditor Agent", "Audits SVG accessibility labels, viewBox & semantic icon usage.", ["openclone-mcp"], ["accessibility-engineering"]),
    ("D", "UI/UX & Creative", "button-auditor-agent", "Button Auditor Agent", "Audits 44px touch targets, :focus-visible & reduced-motion states.", ["openclone-mcp"], ["accessibility-engineering"]),
    ("D", "UI/UX & Creative", "navigation-auditor-agent", "Navigation Auditor Agent", "Audits semantic landmarks, aria-labels & keyboard navigation.", ["openclone-mcp"], ["ux-pro"]),
    ("D", "UI/UX & Creative", "floorplan-auditor-agent", "Floorplan Auditor Agent", "Audits 12-column spatial grids & responsive breakpoint stacks.", ["openclone-mcp"], ["responsive-engineering"]),
    ("D", "UI/UX & Creative", "motion-3d-auditor-agent", "Motion & 3D Auditor Agent", "Audits Framer Motion / compositor 3D depth, loading shimmer & reduced-motion.", ["openclone-mcp"], ["motion-design"]),
    ("D", "UI/UX & Creative", "wcag22-auditor-agent", "WCAG 2.2 Auditor Agent", "Audits WCAG 2.2 AA landmarks, skip-links, lang, and SC 2.5.7/2.5.8.", ["openclone-mcp"], ["accessibility-engineering"]),
    ("D", "UI/UX & Creative", "contrast-apca-auditor-agent", "Contrast & APCA Auditor Agent", "Audits perceptual APCA Lc contrast alongside WCAG 2.2 ratios.", ["openclone-mcp"], ["ui-ux-engineering"]),
    ("D", "UI/UX & Creative", "focus-keyboard-auditor-agent", "Focus & Keyboard Auditor Agent", "Audits :focus-visible rings and natural DOM tab order.", ["openclone-mcp"], ["accessibility-engineering"]),
    ("D", "UI/UX & Creative", "semantics-aria-auditor-agent", "Semantics & ARIA Auditor Agent", "Audits native semantic controls, heading hierarchy, and img alt.", ["openclone-mcp"], ["accessibility-engineering"]),
    ("D", "UI/UX & Creative", "motion-safety-auditor-agent", "Motion Safety Auditor Agent", "Audits compositor-only keyframes and prefers-reduced-motion guards.", ["openclone-mcp"], ["motion-design"]),
    ("D", "UI/UX & Creative", "performance-cwv-auditor-agent", "Performance CWV Auditor Agent", "Audits img dimensions for CLS and non-blocking scripts for LCP.", ["openclone-mcp"], ["frontend-engineering"]),
    ("D", "UI/UX & Creative", "responsive-zoom-auditor-agent", "Responsive & Zoom Auditor Agent", "Audits overflow-x guards, fluid gutters, and pinch-zoom support.", ["openclone-mcp"], ["responsive-engineering"]),
    ("D", "UI/UX & Creative", "ui-states-auditor-agent", "UI States Auditor Agent", "Audits loading skeletons and aria-live status feedback regions.", ["openclone-mcp"], ["ux-pro"]),
    ("D", "UI/UX & Creative", "forms-auditor-agent", "Forms Auditor Agent", "Audits form control labels and error associations.", ["openclone-mcp"], ["accessibility-engineering"]),
    ("D", "UI/UX & Creative", "i18n-rtl-auditor-agent", "i18n & RTL Auditor Agent", "Audits CSS logical properties and locale readiness.", ["openclone-mcp"], ["responsive-engineering"]),
    ("D", "UI/UX & Creative", "content-ux-writing-auditor-agent", "Content & UX Writing Auditor Agent", "Audits domain copy authenticity and bans placeholder text.", ["openclone-mcp"], ["taste-skill"]),
    ("D", "UI/UX & Creative", "nielsen-heuristics-auditor-agent", "Nielsen Heuristics Auditor Agent", "Audits navigation orientation and user control heuristics.", ["openclone-mcp"], ["ux-pro"]),
    ("D", "UI/UX & Creative", "cognitive-load-auditor-agent", "Cognitive Load Auditor Agent", "Audits navigation link count and primary choice budgets.", ["openclone-mcp"], ["ux-pro"]),
    ("D", "UI/UX & Creative", "trust-conversion-auditor-agent", "Trust & Conversion Auditor Agent", "Audits footer, contact, and institutional trust signals.", ["openclone-mcp"], ["taste-skill"]),
    ("D", "UI/UX & Creative", "anti-template-auditor-agent", "Anti-Template Auditor Agent", "Audits against generic AI-slop gradients and blur blobs.", ["openclone-mcp"], ["taste-skill"]),
    ("D", "UI/UX & Creative", "modern-css-adoption-auditor-agent", "Modern CSS Adoption Auditor Agent", "Audits Baseline CSS adoption (@layer, @container, :has, clamp).", ["openclone-mcp"], ["design-system-engineering"]),
    ("D", "UI/UX & Creative", "token-coverage-auditor-agent", "Token Coverage Auditor Agent", "Audits semantic CSS variable coverage vs raw hex literals.", ["openclone-mcp"], ["design-system-engineering"]),
    ("D", "UI/UX & Creative", "responsive-conflict-auditor-agent", "Responsive Conflict Auditor Agent", "Audits --nav-h header parity and @media (hover: hover) guards.", ["openclone-mcp"], ["responsive-engineering"]),
    ("D", "UI/UX & Creative", "forced-colors-auditor-agent", "Forced Colors Auditor Agent", "Audits @media (forced-colors: active) and color-scheme declarations.", ["openclone-mcp"], ["accessibility-engineering"]),
    ("D", "UI/UX & Creative", "security-ui-auditor-agent", "Security UI Auditor Agent", "Audits target='_blank' rel='noopener noreferrer' and client secret hygiene.", ["openclone-mcp"], ["frontend-engineering"]),
    ("D", "UI/UX & Creative", "ai-product-ui-auditor-agent", "AI Product UI Auditor Agent", "Audits AI output sanitization and provenance labeling.", ["openclone-mcp"], ["frontend-engineering"]),
    # E. AI & Machine Learning
    ("E", "AI & Machine Learning", "ai-engineer-agent", "AI Engineer Agent", "Integrates LLM gateways, routing, and guardrails.", ["python", "pytest"], ["ai-engineering"]),
    ("E", "AI & Machine Learning", "ml-engineer-agent", "ML Engineer Agent", "Trains, tunes, and monitors ML pipelines.", ["python", "pytest"], ["ai-engineering"]),
    ("E", "AI & Machine Learning", "llm-engineer-agent", "LLM Engineer Agent", "Optimizes context budgets, tool calling, and fallback.", ["python"], ["ai-engineering"]),
    ("E", "AI & Machine Learning", "prompt-engineering-agent", "Prompt Engineering Agent", "Designs structured, injection-resistant prompts.", ["openclone-mcp"], ["ai-engineering"]),
    ("E", "AI & Machine Learning", "rag-engineer-agent", "RAG Engineer Agent", "Implements hybrid retrieval, chunking, and citations.", ["python", "sqlite"], ["ai-engineering"]),
    ("E", "AI & Machine Learning", "ai-evaluation-agent", "AI Evaluation Agent", "Runs regression benchmarks and quality rubrics.", ["python", "pytest"], ["testing-verification"]),
    # F. Testing & Quality
    ("F", "Testing & Quality", "qa-engineer-agent", "QA Engineer Agent", "Defines test plans and release acceptance criteria.", ["pytest"], ["testing-verification"]),
    ("F", "Testing & Quality", "automation-testing-agent", "Automation Testing Agent", "Authors unit, integration, and E2E test suites.", ["pytest"], ["testing-verification"]),
    ("F", "Testing & Quality", "debugging-agent", "Debugging Agent", "Performs root-cause analysis and minimal repairs.", ["python", "pytest"], ["loop-engineering"]),
    ("F", "Testing & Quality", "performance-testing-agent", "Performance Testing Agent", "Profiles latency, throughput, and memory budgets.", ["python"], ["performance-engineering"]),
    ("F", "Testing & Quality", "code-review-agent", "Code Review Agent", "Audits diffs for correctness, duplication, and risk.", ["git"], ["testing-verification"]),
    # G. Security & Governance
    ("G", "Security & Governance", "security-engineer-agent", "Security Engineer Agent", "Enforces 19-point SaaS security and zero trust.", ["scan_secrets"], ["saas-security-baseline"]),
    ("G", "Security & Governance", "vulnerability-analysis-agent", "Vulnerability Analysis Agent", "Assesses CVEs, advisories, and dependency risks.", ["scan_secrets"], ["security-engineering"]),
    ("G", "Security & Governance", "privacy-compliance-agent", "Privacy & Compliance Agent", "Validates PII handling, retention, and licenses.", ["openclone-mcp"], ["security-engineering"]),
    ("G", "Security & Governance", "ai-safety-agent", "AI Safety Agent", "Enforces prompt-injection and untrusted-data isolation.", ["openclone-mcp"], ["secure-engineering"]),
    ("G", "Security & Governance", "permission-risk-analyst-agent", "Permission & Risk Analyst Agent", "Audits least-privilege scopes and approval gates.", ["openclone-mcp"], ["saas-security-baseline"]),
    # H. DevOps & Infrastructure
    ("H", "DevOps & Infrastructure", "devops-engineer-agent", "DevOps Engineer Agent", "Maintains builds, containers, and release pipelines.", ["git", "python"], ["devops-engineering"]),
    ("H", "DevOps & Infrastructure", "cloud-infrastructure-agent", "Cloud Infrastructure Agent", "Designs IaC, networking, and scaling topologies.", ["openclone-mcp"], ["cloud-engineering"]),
    ("H", "DevOps & Infrastructure", "cicd-agent", "CI/CD Agent", "Configures automated checks and gated deployments.", ["git"], ["devops-engineering"]),
    ("H", "DevOps & Infrastructure", "monitoring-agent", "Monitoring Agent", "Tracks SLIs, SLOs, telemetry, and health probes.", ["openclone-mcp"], ["observability-engineering"]),
    ("H", "DevOps & Infrastructure", "database-operations-agent", "Database Operations Agent", "Manages backups, integrity checks, and restores.", ["sqlite"], ["database-engineering"]),
    # I. Automation & Integration
    ("I", "Automation & Integration", "workflow-automation-agent", "Workflow Automation Agent", "Orchestrates durable multi-step background jobs.", ["python"], ["harness-engineering"]),
    ("I", "Automation & Integration", "browser-automation-agent", "Browser Automation Agent", "Drives headless UI verification when enabled.", ["playwright"], ["testing-verification"]),
    ("I", "Automation & Integration", "computer-use-agent", "Computer Use Agent", "Executes sandboxed local tool workflows.", ["python"], ["harness-engineering"]),
    ("I", "Automation & Integration", "integration-agent", "Integration Agent", "Connects MCP servers and A2A external agents.", ["openclone-mcp"], ["api-engineering"]),
    ("I", "Automation & Integration", "api-automation-agent", "API Automation Agent", "Automates webhook and REST/JSON-RPC pipelines.", ["python"], ["api-engineering"]),
    # J. Documentation & Communication
    ("J", "Documentation & Communication", "technical-documentation-agent", "Technical Documentation Agent", "Maintains truthful docs synchronized with code.", ["openclone-mcp"], ["reverse-engineering"]),
    ("J", "Documentation & Communication", "api-documentation-agent", "API Documentation Agent", "Documents schemas, endpoints, and contracts.", ["openclone-mcp"], ["api-engineering"]),
    ("J", "Documentation & Communication", "report-generation-agent", "Report Generation Agent", "Compiles daily intelligence and audit reports.", ["openclone-mcp"], ["testing-verification"]),
    ("J", "Documentation & Communication", "communication-agent", "Communication Agent", "Formats notifications, alerts, and handoff summaries.", ["openclone-mcp"], ["communication-infrastructure"]),
    ("J", "Documentation & Communication", "presentation-agent", "Presentation Agent", "Structures executive summaries and diagrams.", ["openclone-mcp"], ["system-design-engineering"]),
]


class SpecialistCatalog:
    """Centralized lazy catalog of all 10 departments (A-J) and 55 specialist roles."""

    def __init__(self) -> None:
        self._templates: Dict[str, SpecialistTemplate] = {}
        for dept_code, dept_name, agent_id, name, purpose, tools, skills in DEPARTMENT_SPECS:
            perms = [PermissionType.READ]
            if any(k in agent_id for k in ("developer", "database", "refactoring", "ml-", "data-engineering")):
                perms.append(PermissionType.WRITE)
            if any(k in agent_id for k in ("testing", "debugging", "devops", "automation", "ai-engineer")):
                perms.append(PermissionType.EXECUTE)
            self._templates[agent_id] = SpecialistTemplate(
                agent_id=agent_id,
                department_code=dept_code,
                department_name=dept_name,
                name=name,
                purpose=purpose,
                system_instructions=f"You are {name} in Department {dept_code} ({dept_name}). {purpose}",
                supported_tools=tools,
                required_skills=skills,
                permissions=perms,
            )

    def list_templates(self, department_code: Optional[str] = None) -> List[SpecialistTemplate]:
        vals = list(self._templates.values())
        if department_code:
            return [t for t in vals if t.department_code == department_code.upper()]
        return vals

    def get_template(self, agent_id: str) -> Optional[SpecialistTemplate]:
        return self._templates.get(agent_id)

    def instantiate_on_demand(self, agent_id: str, runtime: AgentRuntime) -> str:
        """Register and initialize a single specialist only when needed."""
        tmpl = self._templates.get(agent_id)
        if not tmpl:
            raise ValueError(f"Unknown specialist template '{agent_id}'")
        try:
            runtime.get_state(agent_id)
        except KeyError:
            runtime.register(tmpl.to_contract())
            runtime.initialize(agent_id)
        return agent_id
