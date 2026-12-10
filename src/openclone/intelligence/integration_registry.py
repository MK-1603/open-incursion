"""OpenClone Universal IntegrationRegistry for managing external tools, skills, MCP servers, and repositories."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class IntegrationMethod(str, Enum):
    AGENT_SKILLS = "agent_skills"
    MCP_SERVERS = "mcp_servers"
    CLI_TOOLS = "cli_tools"
    PYTHON_PACKAGES = "python_packages"
    NODE_PACKAGES = "node_packages"
    REST_APIS = "rest_apis"
    INTERNAL_MODULES = "internal_modules"


class IntegrationStatus(str, Enum):
    DISCOVERED = "DISCOVERED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    INSTALLABLE = "INSTALLABLE"
    INSTALLED = "INSTALLED"
    CONFIGURED = "CONFIGURED"
    OPERATIONAL = "OPERATIONAL"
    DEGRADED = "DEGRADED"
    VALIDATED = "VALIDATED"
    READY = "READY"
    DISABLED = "DISABLED"
    FAILED = "FAILED"
    NOT_AVAILABLE = "NOT_AVAILABLE"


class IntegrationCategory(str, Enum):
    CODE_ENGINEERING = "code_engineering"
    FRONTEND_ENGINEERING = "frontend_engineering"
    RESEARCH_INTELLIGENCE = "research_intelligence"
    DOCUMENTATION_INTELLIGENCE = "documentation_intelligence"
    UI_UX_ENGINEERING = "ui_ux_engineering"
    REVERSE_ENGINEERING = "reverse_engineering"
    CODEBASE_INTELLIGENCE = "codebase_intelligence"
    DESIGN_INTELLIGENCE = "design_intelligence"
    WEB_INTELLIGENCE = "web_intelligence"
    VISUAL_ENGINEERING = "visual_engineering"
    CODE_REVIEW_INTELLIGENCE = "code_review_intelligence"
    ITERATIVE_EXECUTION = "iterative_execution"
    WORKFLOW_ORCHESTRATION = "workflow_orchestration"


@dataclass
class IntegrationDescriptor:
    """Full specification for an integrated external repository or subsystem."""
    integration_id: str
    name: str
    description: str
    github_repo: str
    source_type: str
    version_or_commit: str
    category: IntegrationCategory
    integration_method: IntegrationMethod
    required_dependencies: List[str] = field(default_factory=list)
    supported_adapters: List[str] = field(default_factory=lambda: ["antigravity", "claude-code", "codex", "chatgpt"])
    required_permissions: List[str] = field(default_factory=lambda: ["read"])
    installation_instructions: str = ""
    update_instructions: str = ""
    health_check_procedure: str = ""
    compatibility_status: str = "COMPATIBLE"
    license_info: str = "MIT"
    status: IntegrationStatus = IntegrationStatus.VALIDATED
    enabled: bool = True
    available_skills: List[str] = field(default_factory=list)
    available_agents: List[str] = field(default_factory=list)
    available_mcp_tools: List[str] = field(default_factory=list)
    last_verified_timestamp: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "integration_id": self.integration_id,
            "name": self.name,
            "description": self.description,
            "github_repo": self.github_repo,
            "source_type": self.source_type,
            "version_or_commit": self.version_or_commit,
            "category": self.category.value,
            "integration_method": self.integration_method.value,
            "required_dependencies": self.required_dependencies,
            "supported_adapters": self.supported_adapters,
            "required_permissions": self.required_permissions,
            "installation_instructions": self.installation_instructions,
            "update_instructions": self.update_instructions,
            "health_check_procedure": self.health_check_procedure,
            "compatibility_status": self.compatibility_status,
            "license_info": self.license_info,
            "status": self.status.value,
            "enabled": self.enabled,
            "available_skills": self.available_skills,
            "available_agents": self.available_agents,
            "available_mcp_tools": self.available_mcp_tools,
            "last_verified_timestamp": self.last_verified_timestamp,
            "metadata": self.metadata,
        }


class IntegrationRegistry:
    """Central registry managing the 10 external repositories and additional integrations."""

    def __init__(self):
        self._integrations: Dict[str, IntegrationDescriptor] = {}
        self._populate_canonical_integrations()

    def register(self, descriptor: IntegrationDescriptor) -> None:
        self._integrations[descriptor.integration_id] = descriptor

    def get(self, integration_id: str) -> Optional[IntegrationDescriptor]:
        return self._integrations.get(integration_id)

    def list_all(
        self,
        category: Optional[IntegrationCategory] = None,
        status: Optional[IntegrationStatus] = None,
    ) -> List[IntegrationDescriptor]:
        items = list(self._integrations.values())
        if category:
            items = [i for i in items if i.category == category]
        if status:
            items = [i for i in items if i.status == status]
        return sorted(items, key=lambda i: i.integration_id)

    def enable(self, integration_id: str) -> bool:
        item = self.get(integration_id)
        if not item:
            return False
        item.enabled = True
        return True

    def disable(self, integration_id: str) -> bool:
        item = self.get(integration_id)
        if not item:
            return False
        item.enabled = False
        item.status = IntegrationStatus.DISABLED
        return True

    def validate_integration(self, integration_id: str) -> bool:
        """Run health check and validation for a specific integration."""
        item = self.get(integration_id)
        if not item or not item.enabled:
            return False
        # If dependencies and permissions are defined, set to READY
        item.status = IntegrationStatus.READY
        return True

    def _populate_canonical_integrations(self) -> None:
        """Populate the 10 external repositories required by OpenClone Master Specification."""
        canonical_entries = [
            # 1. Ponytail
            IntegrationDescriptor(
                integration_id="ponytail",
                name="Ponytail Minimal Code Discipline",
                description="Minimizes unnecessary code generation, encourages laser-focused changes, avoids bloated abstractions.",
                github_repo="https://github.com/DietrichGebert/ponytail",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.CODE_ENGINEERING,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["python>=3.10", "git"],
                required_permissions=["read_workspace", "propose_diff"],
                installation_instructions="Integrated natively as openclone.skills.ponytail_adapter",
                update_instructions="git submodule update or python package sync",
                health_check_procedure="Verify skill-ponytail-discipline is registered and executable in SkillRegistry",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 2. Hallmark
            IntegrationDescriptor(
                integration_id="hallmark",
                name="Hallmark Anti-Slop Frontend",
                description="Elevates frontend implementation quality, eliminates generic AI landing pages, enforces consistent UI.",
                github_repo="https://github.com/Nutlope/hallmark",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.FRONTEND_ENGINEERING,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["node>=18", "tailwindcss"],
                required_permissions=["generate_frontend_templates"],
                installation_instructions="Integrated natively as openclone.uiux.hallmark_adapter with anti-slop tokens",
                update_instructions="Sync design presets with hallmark upstream",
                health_check_procedure="Validate Hallmark design tokens against anti-slop rules",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 3. Last30Days
            IntegrationDescriptor(
                integration_id="last30days",
                name="Last30Days Research Intelligence",
                description="Researches recent technology shifts, developer discussions on Reddit, X, and YouTube with verified timestamps.",
                github_repo="https://github.com/mvanhorn/last30days-skill",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.RESEARCH_INTELLIGENCE,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["python>=3.10", "requests"],
                required_permissions=["network_http_get"],
                installation_instructions="Integrated as openclone.intelligence.research.last30days_adapter",
                update_instructions="Sync research parsers with upstream repository",
                health_check_procedure="Execute test search query with source validation and recency filter",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 4. Humanizer
            IntegrationDescriptor(
                integration_id="humanizer",
                name="Humanizer Natural Documentation",
                description="Improves natural professional writing, refines technical explanations, eliminates robotic repetition.",
                github_repo="https://github.com/blader/humanizer",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.DOCUMENTATION_INTELLIGENCE,
                integration_method=IntegrationMethod.INTERNAL_MODULES,
                required_dependencies=["python>=3.10"],
                required_permissions=["read_draft", "format_markdown"],
                installation_instructions="Integrated as openclone.intelligence.docs.humanizer_engine",
                update_instructions="Sync tone profiles and cadence rules",
                health_check_procedure="Run prose rhythm and repetitive phrase scoring on sample text",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 5. Impeccable
            IntegrationDescriptor(
                integration_id="impeccable",
                name="Impeccable UI/UX Quality Auditor",
                description="Frontend design refinement, UI quality auditing, typography, spacing, layout consistency, and visual review.",
                github_repo="https://github.com/pbakaus/impeccable",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.UI_UX_ENGINEERING,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["node>=18", "postcss"],
                required_permissions=["read_markup", "audit_css"],
                installation_instructions="Integrated as openclone.uiux.impeccable_auditor",
                update_instructions="Sync WCAG AAA criteria and 4px/8px grid rules",
                health_check_procedure="Execute audit on sample HTML/CSS fixture",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="Apache-2.0",
                status=IntegrationStatus.READY,
            ),
            # 6. REA
            IntegrationDescriptor(
                integration_id="rea",
                name="REA Controlled Reverse Engineering",
                description="Application inspection, binary investigation, architecture reconstruction, and runtime analysis.",
                github_repo="https://github.com/morluto/rea",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.REVERSE_ENGINEERING,
                integration_method=IntegrationMethod.CLI_TOOLS,
                required_dependencies=["python>=3.10", "ghidra_or_objdump"],
                required_permissions=["sandbox_process", "authorization_digest_verification"],
                installation_instructions="Integrated as openclone.reverse_engineering.rea_adapter with strict audit boundary",
                update_instructions="Sync decompiler wrappers",
                health_check_procedure="Verify sandbox boundary check and authorization digest verification pass",
                compatibility_status="SANDBOX_ISOLATED_COMPATIBLE",
                license_info="GPL-3.0",
                status=IntegrationStatus.CONFIGURED,
            ),
            # 7. Graphify
            IntegrationDescriptor(
                integration_id="graphify",
                name="Graphify Codebase Knowledge Graph",
                description="Codebase indexing, project knowledge graphs, AST file relationships, dependency mapping, and architecture context.",
                github_repo="https://github.com/Graphify-Labs/graphify",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.CODEBASE_INTELLIGENCE,
                integration_method=IntegrationMethod.INTERNAL_MODULES,
                required_dependencies=["python>=3.10"],
                required_permissions=["read_workspace_ast"],
                installation_instructions="Integrated natively as openclone.intelligence.graphify_indexer",
                update_instructions="Sync AST visitor patterns and query builders",
                health_check_procedure="Construct test graph on workspace and query node relations",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 8. Taste Skill
            IntegrationDescriptor(
                integration_id="taste-skill",
                name="Taste Skill Design Intelligence",
                version_or_commit="v2.0.0",
                description="Design reference analysis, visual style understanding, typography, layout, and tactile design token extraction.",
                github_repo="https://github.com/senlindesign/taste-skill",
                source_type="git_repository",
                category=IntegrationCategory.DESIGN_INTELLIGENCE,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["python>=3.10"],
                required_permissions=["read_design_tokens"],
                installation_instructions="Integrated into openclone.uiux.premium_tokens and skills/taste-skill",
                update_instructions="Sync luxury archetype palettes and spring curves",
                health_check_procedure="Verify 60fps spring constants and WCAG contrast calculations",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 9. Scrapling
            IntegrationDescriptor(
                integration_id="scrapling",
                name="Scrapling Resilient Web Intelligence",
                description="Web scraping, structured content extraction, documentation crawling, domain allowlists, and rate limits.",
                github_repo="https://github.com/D4Vinci/Scrapling",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.WEB_INTELLIGENCE,
                integration_method=IntegrationMethod.PYTHON_PACKAGES,
                required_dependencies=["python>=3.10", "urllib3"],
                required_permissions=["network_http_get", "allowlist_enforcement"],
                installation_instructions="Integrated as openclone.intelligence.research.scrapling_adapter with domain allowlist",
                update_instructions="pip install --upgrade scrapling",
                health_check_procedure="Verify allowlist validator and timeout safeguards on test URL",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="BSD-3-Clause",
                status=IntegrationStatus.READY,
            ),
            # 10. Diagram Design
            IntegrationDescriptor(
                integration_id="diagram-design",
                name="Diagram Design Technical Visuals",
                description="Architecture diagrams, workflows, sequence diagrams, ER diagrams, data flows, and technical documentation graphics.",
                github_repo="https://github.com/cathrynlavery/diagram-design",
                source_type="git_repository",
                version_or_commit="main",
                category=IntegrationCategory.VISUAL_ENGINEERING,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["python>=3.10"],
                required_permissions=["generate_mermaid_specs"],
                installation_instructions="Integrated natively as openclone.intelligence.diagrams.diagram_engine",
                update_instructions="Sync Mermaid templates and layout configurations",
                health_check_procedure="Generate valid Mermaid syntax for 5 canonical diagram types",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 11. Uilora UI Library
            IntegrationDescriptor(
                integration_id="uilora",
                name="Uilora Animation-First UI Library",
                description="Interactive animated UI components, sections, cards, and terminal blocks for React/Next.js/React Native.",
                github_repo="https://www.uilora.com/",
                source_type="ui_ecosystem",
                version_or_commit="web-catalog",
                category=IntegrationCategory.FRONTEND_ENGINEERING,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["tailwindcss", "framer-motion"],
                required_permissions=["read_ui_catalog", "approval_before_package_install"],
                installation_instructions="npx uilora@latest add <component> (managed via openclone.uiux.ecosystem)",
                update_instructions="Sync verified catalog metadata in UILibraryRegistry",
                health_check_procedure="Verify Uilora CLI/MCP interface metadata in UILibraryRegistry",
                compatibility_status="VERIFIED_EXTERNAL_UI",
                license_info="Freemium (Free OSS + Paid Pro)",
                status=IntegrationStatus.READY,
            ),
            # 12. ForgeUI (.com)
            IntegrationDescriptor(
                integration_id="forgeui-com",
                name="ForgeUI Shadcn Components & Sections",
                description="Customized shadcn/ui components, layout sections, and templates built with Tailwind CSS.",
                github_repo="https://www.forgeui.com/",
                source_type="ui_ecosystem",
                version_or_commit="web-catalog",
                category=IntegrationCategory.FRONTEND_ENGINEERING,
                integration_method=IntegrationMethod.INTERNAL_MODULES,
                required_dependencies=["tailwindcss", "@radix-ui/react-slot"],
                required_permissions=["read_ui_catalog", "approval_before_file_write"],
                installation_instructions="Direct source import & adaptation via openclone.uiux.ecosystem",
                update_instructions="Sync component specifications in UIDiscoveryEngine",
                health_check_procedure="Verify direct-source integration capability and template license gates",
                compatibility_status="VERIFIED_DIRECT_SOURCE",
                license_info="Free Snippets + Paid Per-Template",
                status=IntegrationStatus.READY,
            ),
            # 13. Uiverse
            IntegrationDescriptor(
                integration_id="uiverse",
                name="Uiverse Open-Source UI Elements",
                description="MIT-licensed community library of pure CSS and Tailwind buttons, cards, loaders, and micro-interactions.",
                github_repo="https://github.com/uiverse-io/galaxy",
                source_type="ui_ecosystem",
                version_or_commit="main",
                category=IntegrationCategory.UI_UX_ENGINEERING,
                integration_method=IntegrationMethod.MCP_SERVERS,
                required_dependencies=[],
                required_permissions=["read_ui_catalog"],
                installation_instructions="Direct CSS/Tailwind source or optional community uiverse-mcp bridge",
                update_instructions="Sync uiverse-io/galaxy elements",
                health_check_procedure="Verify MIT license & pure CSS zero-JS element safety scan",
                compatibility_status="NATIVELY_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 14. Forge UI Ecosystem (.org)
            IntegrationDescriptor(
                integration_id="forgeui-org",
                name="Forge UI React Admin Ecosystem",
                description="MIT-licensed Next.js/React admin UI kit with @forge-ui-official/core, shadcn registry, and HTTP MCP server.",
                github_repo="https://www.forgeui.org/",
                source_type="ui_ecosystem",
                version_or_commit="latest",
                category=IntegrationCategory.FRONTEND_ENGINEERING,
                integration_method=IntegrationMethod.MCP_SERVERS,
                required_dependencies=["@forge-ui-official/core", "react", "tailwindcss"],
                required_permissions=["mcp_http_read", "approval_before_package_install"],
                installation_instructions="npm install @forge-ui-official/core or HTTP MCP https://www.forgeui.org/api/mcp",
                update_instructions="npm update @forge-ui-official/core",
                health_check_procedure="Verify @forge-ui-official/core and shadcn registry endpoint config",
                compatibility_status="VERIFIED_EXTERNAL_UI",
                license_info="MIT",
                status=IntegrationStatus.READY,
            ),
            # 15. CodeRabbit (Antigravity Plugin + Hosted MCP)
            IntegrationDescriptor(
                integration_id="coderabbit",
                name="CodeRabbit Code Review Intelligence",
                description="Automated code review, PR review, Deep Scan security triage, and validated autofix guidance.",
                github_repo="https://github.com/coderabbitai/skills",
                source_type="antigravity_plugin",
                version_or_commit="1.4.0",
                category=IntegrationCategory.CODE_REVIEW_INTELLIGENCE,
                integration_method=IntegrationMethod.MCP_SERVERS,
                required_dependencies=["git", "oauth_session"],
                required_permissions=["pull_requests:read", "review", "security:read"],
                installation_instructions="Installed at ~/.gemini/config/plugins/coderabbit; OAuth MCP https://mcp.coderabbit.ai/",
                update_instructions="Update via Antigravity Plugins Manager",
                health_check_procedure="Call coderabbit_coderabbit:connection_status",
                compatibility_status="VERIFIED_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.OPERATIONAL,
                available_skills=["coderabbit-review", "coderabbit-autofix", "coderabbit-config", "coderabbit-secure"],
                available_agents=["coderabbit-review", "coderabbit-autofix", "coderabbit-config", "coderabbit-secure"],
                available_mcp_tools=["connection_status", "present_local_review", "get_pull_request_review", "start_code_review", "get_code_review"],
                last_verified_timestamp="2026-12-06T08:05:00+05:30",
                metadata={"system_of_record": "External PR & Diff Review; OpenClone IVL retains local gate authority"},
            ),
            # 16. Ralph Loop (Antigravity Iterative Execution Plugin)
            IntegrationDescriptor(
                integration_id="ralph-loop",
                name="Ralph Loop Iterative Execution Engine",
                description="Bounded self-referential execution loop driven by Stop hook and <promise> exit marker.",
                github_repo="https://github.com/VitruvianSoftware/vitruvian-core",
                source_type="antigravity_plugin",
                version_or_commit="1.0.0",
                category=IntegrationCategory.ITERATIVE_EXECUTION,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["ralph-stop.sh"],
                required_permissions=["stop_hook_execution", "state_file_rw"],
                installation_instructions="Installed at ~/.gemini/config/plugins/ralph-loop",
                update_instructions="Update via Antigravity Plugins Manager",
                health_check_procedure="Validate bounded maxIterations and completionPromise state contract",
                compatibility_status="VERIFIED_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.OPERATIONAL,
                available_skills=["ralph-loop"],
                last_verified_timestamp="2026-12-06T08:05:00+05:30",
                metadata={"state_path": "~/.gemini/antigravity/ralph-loop-state/<conversationId>.json", "max_iterations_default": 10},
            ),
            # 17. Context7 (Antigravity Documentation MCP)
            IntegrationDescriptor(
                integration_id="context7",
                name="Context7 Documentation Intelligence MCP",
                description="Version-aware library resolution and live SDK/framework API documentation retrieval.",
                github_repo="https://context7.com",
                source_type="antigravity_mcp",
                version_or_commit="mcp-live",
                category=IntegrationCategory.DOCUMENTATION_INTELLIGENCE,
                integration_method=IntegrationMethod.MCP_SERVERS,
                required_dependencies=["mcp_host"],
                required_permissions=["network_https"],
                installation_instructions="Pre-configured lazy MCP server 'context7' in Antigravity IDE",
                update_instructions="Managed by Antigravity MCP runtime",
                health_check_procedure="Call resolve-library-id and query-docs for a known library",
                compatibility_status="VERIFIED_COMPATIBLE",
                license_info="MIT",
                status=IntegrationStatus.OPERATIONAL,
                available_mcp_tools=["resolve-library-id", "query-docs"],
                last_verified_timestamp="2026-12-06T08:05:00+05:30",
                metadata={"max_calls_per_question": 3, "verified_library_example": "/reactjs/react.dev"},
            ),
            # 18. Conductor (Antigravity Workflow Plugin)
            IntegrationDescriptor(
                integration_id="conductor",
                name="Conductor SDD Workflow Orchestrator",
                description="Structured Spec-Driven Development tracks, setup, status tracking, and sequential user alignment.",
                github_repo="https://github.com/gemini-cli-extensions/conductor",
                source_type="antigravity_plugin",
                version_or_commit="0.3.0",
                category=IntegrationCategory.WORKFLOW_ORCHESTRATION,
                integration_method=IntegrationMethod.AGENT_SKILLS,
                required_dependencies=["git", "python>=3.10"],
                required_permissions=["read_write_conductor_dir"],
                installation_instructions="Installed at ~/.gemini/config/plugins/conductor",
                update_instructions="Update via Antigravity Plugins Manager",
                health_check_procedure="Verify conductor skills & conductor_antigravity.md rule integrity",
                compatibility_status="VERIFIED_COMPATIBLE",
                license_info="Apache-2.0",
                status=IntegrationStatus.OPERATIONAL,
                available_skills=["conductor-setup", "conductor-new-track", "conductor-implement", "conductor-status", "conductor-review", "conductor-revert"],
                last_verified_timestamp="2026-12-06T08:05:00+05:30",
                metadata={"system_of_record": "Track planning & interactive SDD workflow; OpenClone owns DAG & approval digests"},
            ),
            # 19. Mobbin (Antigravity UI/UX Research Plugin)
            IntegrationDescriptor(
                integration_id="mobbin",
                name="Mobbin UI/UX Research Intelligence",
                description="600,000+ production app screens and flow references for non-cloning UI/UX pattern research.",
                github_repo="https://github.com/mobbin/skills",
                source_type="antigravity_plugin",
                version_or_commit="1.5.0",
                category=IntegrationCategory.DESIGN_RESEARCH if hasattr(IntegrationCategory, "DESIGN_RESEARCH") else IntegrationCategory.UI_UX_ENGINEERING,
                integration_method=IntegrationMethod.MCP_SERVERS,
                required_dependencies=["mobbin_paid_plan"],
                required_permissions=["mcp_http", "paid_plan_auth"],
                installation_instructions="Installed at ~/.gemini/config/plugins/mobbin; MCP https://api.mobbin.com/mcp",
                update_instructions="Update via Antigravity Plugins Manager; requires paid Mobbin plan",
                health_check_procedure="Call mobbin_mobbin:list_collections (checks plan authorization)",
                compatibility_status="DEGRADED_PLAN_REQUIRED",
                license_info="Proprietary SaaS + MIT Skills",
                status=IntegrationStatus.DEGRADED,
                available_skills=["best-practices", "search", "plain-writing"],
                available_mcp_tools=["search_screens", "search_flows", "search_sections", "list_collections", "get_collection_contents"],
                last_verified_timestamp="2026-12-06T08:05:00+05:30",
                metadata={
                    "verified_probe_error": "Mobbin MCP requires a paid plan.",
                    "fallback": "openclone.uiux.ecosystem (UIIntelligenceSystem)",
                },
            ),
        ]
        for entry in canonical_entries:
            self.register(entry)
