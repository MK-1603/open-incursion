"""OpenClone Universal ToolRegistry for external tool lifecycle, permissions, health checks, and workflow mapping."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
import shutil
import subprocess


class ToolCategory(str, Enum):
    CLI = "cli"
    MCP_SERVER = "mcp_server"
    PYTHON_PACKAGE = "python_package"
    NODE_PACKAGE = "node_package"
    SYSTEM_BINARY = "system_binary"
    INTERNAL_UTILITY = "internal_utility"
    PLANNING = "planning"
    AI_DEVELOPMENT = "ai_development"
    CODE_QUALITY = "code_quality"
    BROWSER_ENGINEERING = "browser_engineering"
    WORKFLOW_ORCHESTRATION = "workflow_orchestration"
    DESIGN_RESEARCH = "design_research"


class ToolStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    MISSING_DEPENDENCY = "MISSING_DEPENDENCY"
    UNINSTALLED = "UNINSTALLED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    HEALTH_CHECK_FAILED = "HEALTH_CHECK_FAILED"
    DISABLED = "DISABLED"


ENGINEERING_WORKFLOW_STAGES: List[str] = [
    "Research",
    "Requirements",
    "Architecture",
    "Planning",
    "Implementation",
    "Documentation",
    "Browser Testing",
    "Code Review",
    "Validation",
    "Deployment",
]


@dataclass
class ToolDescriptor:
    """Specification of an engineering tool, AI agent platform, CLI, or MCP server."""
    id: str
    name: str
    version: str
    category: ToolCategory
    description: str
    executable_name: Optional[str] = None
    required_permissions: List[str] = field(default_factory=lambda: ["read"])
    supported_os: List[str] = field(default_factory=lambda: ["windows", "linux", "darwin"])
    install_instructions: str = ""
    update_instructions: str = ""
    health_check_command: Optional[List[str]] = None
    enabled: bool = True
    responsibilities: List[str] = field(default_factory=list)
    capabilities: List[str] = field(default_factory=list)
    configuration: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    documentation_reference: str = ""
    maintenance_status: str = "ACTIVE"
    integration_status: str = "CONFIGURED"
    workflow_stages: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    entity_kind: str = "developer_tool"  # developer_tool, runtime, executable_capability, external_service
    supported_operations: List[str] = field(default_factory=list)
    related_departments: List[str] = field(default_factory=list)
    related_roles: List[str] = field(default_factory=list)
    related_skills: List[str] = field(default_factory=list)
    related_technologies: List[str] = field(default_factory=list)
    related_frameworks: List[str] = field(default_factory=list)
    compatible_agents: List[str] = field(default_factory=list)
    input_contract: Dict[str, str] = field(default_factory=dict)
    output_contract: Dict[str, str] = field(default_factory=dict)

    def check_health(self) -> ToolStatus:
        """Run health check to verify tool presence and responsiveness."""
        if not self.enabled:
            return ToolStatus.DISABLED
        if self.integration_status in ("DISCOVERED", "NOT_AVAILABLE"):
            return ToolStatus.UNINSTALLED
        if self.executable_name:
            if not shutil.which(self.executable_name):
                return ToolStatus.UNINSTALLED
        if self.health_check_command:
            try:
                res = subprocess.run(
                    self.health_check_command,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=5,
                )
                if res.returncode == 0:
                    return ToolStatus.AVAILABLE
                return ToolStatus.HEALTH_CHECK_FAILED
            except Exception:
                return ToolStatus.HEALTH_CHECK_FAILED
        return ToolStatus.AVAILABLE

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_id": self.id,
            "name": self.name,
            "version": self.version,
            "category": self.category.value,
            "description": self.description,
            "responsibilities": self.responsibilities,
            "capabilities": self.capabilities,
            "install_instructions": self.install_instructions,
            "configuration": self.configuration,
            "dependencies": self.dependencies,
            "required_permissions": self.required_permissions,
            "documentation_reference": self.documentation_reference,
            "maintenance_status": self.maintenance_status,
            "integration_status": self.integration_status,
            "workflow_stages": self.workflow_stages,
            "entity_kind": self.entity_kind,
            "supported_operations": self.supported_operations,
            "related_departments": self.related_departments,
            "related_roles": self.related_roles,
            "related_skills": self.related_skills,
            "related_technologies": self.related_technologies,
            "related_frameworks": self.related_frameworks,
            "compatible_agents": self.compatible_agents,
            "input_contract": self.input_contract,
            "output_contract": self.output_contract,
            "enabled": self.enabled,
            "metadata": self.metadata,
        }


class ToolRegistry:
    """Central registry tracking all system, planning, browser, AI dev, and MCP tools."""

    def __init__(self):
        self._tools: Dict[str, ToolDescriptor] = {}
        self._populate_canonical_tools()
        self._populate_engineering_relationships()

    def _populate_engineering_relationships(self) -> None:
        """Bind existing tools to engineering departments, roles, skills, technologies, and agents."""
        rel_map: Dict[str, Dict[str, Any]] = {
            "tool-python": {
                "entity_kind": "runtime",
                "depts": ["backend-engineering", "ai-engineering", "quality-assurance"],
                "roles": ["backend-engineer", "ai-engineer", "automation-test-engineer"],
                "skills": ["backend-engineering", "ai-engineering", "loop-engineering"],
                "techs": ["Python", "FastAPI", "Django"],
                "agents": ["backend-agent", "ai-engineering-agent", "test-qa-agent"],
            },
            "tool-git": {
                "entity_kind": "developer_tool",
                "depts": ["software-architecture", "devops-engineering", "quality-assurance"],
                "roles": ["software-engineer", "devops-engineer", "release-engineer", "independent-verifier"],
                "skills": ["backend-architecture", "harness-engineering"],
                "techs": ["Python", "TypeScript", "Docker"],
                "agents": ["orchestrator", "devops-release-agent", "independent-verifier-agent"],
            },
            "tool-npm": {
                "entity_kind": "developer_tool",
                "depts": ["frontend-engineering", "uiux-engineering"],
                "roles": ["frontend-engineer", "full-stack-engineer", "ui-engineer"],
                "skills": ["frontend-engineering", "ui-ux-engineering"],
                "techs": ["TypeScript", "JavaScript", "React", "Next.js"],
                "agents": ["frontend-agent", "ui-design-agent"],
            },
            "tool-pytest": {
                "entity_kind": "executable_capability",
                "depts": ["quality-assurance", "backend-engineering"],
                "roles": ["qa-engineer", "automation-test-engineer", "sdet", "independent-verifier"],
                "skills": ["loop-engineering", "harness-engineering"],
                "techs": ["Python"],
                "agents": ["test-qa-agent", "independent-verifier-agent"],
            },
            "tool-ralph-loop": {
                "entity_kind": "executable_capability",
                "depts": ["quality-assurance", "backend-engineering"],
                "roles": ["sdet", "reliability-test-engineer", "ai-automation-engineer"],
                "skills": ["loop-engineering"],
                "techs": ["Python"],
                "agents": ["loop-engineering-agent", "test-qa-agent"],
            },
        }
        for tid, tool in self._tools.items():
            cfg = rel_map.get(tid)
            if cfg:
                tool.entity_kind = cfg["entity_kind"]
                tool.related_departments = list(cfg["depts"])
                tool.related_roles = list(cfg["roles"])
                tool.related_skills = list(cfg["skills"])
                tool.related_technologies = list(cfg["techs"])
                tool.compatible_agents = list(cfg["agents"])
            if not tool.supported_operations:
                tool.supported_operations = list(tool.capabilities or ["execute"])
            if not tool.input_contract:
                tool.input_contract = {"target": "Scoped workspace or artifact parameters"}
            if not tool.output_contract:
                tool.output_contract = {"result": "Structured stdout/JSON output and exit status"}

        # Ensure essential build/test runners are registered and linked cleanly
        import sys as _sys
        if "tool-npm" not in self._tools:
            self.register(ToolDescriptor(
                id="tool-npm",
                name="npm",
                version="11.x",
                category=ToolCategory.CLI,
                description="Standard Node.js / Next.js / React package manager and build runner.",
                executable_name="npm",
                entity_kind="developer_tool",
                related_departments=["frontend-engineering", "uiux-engineering"],
                related_roles=["frontend-engineer", "full-stack-engineer", "ui-engineer"],
                related_skills=["frontend-engineering", "ui-ux-engineering"],
                related_technologies=["TypeScript", "JavaScript", "React", "Next.js"],
                compatible_agents=["agent-frontend-craftsman", "agent-uiux-auditor"],
                workflow_stages=["Implementation", "Validation"],
            ))
        if "tool-pytest" not in self._tools:
            self.register(ToolDescriptor(
                id="tool-pytest",
                name="pytest",
                version="8.x",
                category=ToolCategory.CODE_QUALITY,
                description="Python automated unit, integration, regression, and security test runner.",
                executable_name=None,
                health_check_command=[_sys.executable, "-m", "pytest", "--version"],
                entity_kind="executable_capability",
                related_departments=["quality-assurance", "backend-engineering"],
                related_roles=["qa-engineer", "automation-test-engineer", "sdet", "independent-verifier"],
                related_skills=["loop-engineering", "harness-engineering"],
                related_technologies=["Python"],
                compatible_agents=["agent-qa-automation", "agent-independent-verifier"],
                workflow_stages=["Validation"],
            ))

    def verify_tool_availability(self, tool_id: str) -> Dict[str, Any]:
        tool = self.get(tool_id)
        if not tool:
            return {"tool_id": tool_id, "registered": False, "available": False, "status": "NOT_REGISTERED"}
        status = tool.check_health()
        return {
            "tool_id": tool_id,
            "registered": True,
            "available": status == ToolStatus.AVAILABLE,
            "status": status.value,
            "entity_kind": tool.entity_kind,
        }

    def find_by_role(self, role_id: str) -> List[ToolDescriptor]:
        rl = role_id.lower()
        return [t for t in self.list_all() if any(rl in r.lower() for r in t.related_roles)]

    def find_by_skill(self, skill_id: str) -> List[ToolDescriptor]:
        sl = skill_id.lower()
        return [t for t in self.list_all() if any(sl in s.lower() for s in t.related_skills)]

    def find_by_technology(self, tech_name: str) -> List[ToolDescriptor]:
        tl = tech_name.lower()
        return [t for t in self.list_all() if any(tl in x.lower() for x in t.related_technologies)]

    def find_by_agent(self, agent_id: str) -> List[ToolDescriptor]:
        al = agent_id.lower()
        return [t for t in self.list_all() if any(al in a.lower() for a in t.compatible_agents)]

    def register(self, tool: ToolDescriptor) -> None:
        self._tools[tool.id] = tool

    def get(self, tool_id: str) -> Optional[ToolDescriptor]:
        return self._tools.get(tool_id)

    def list_all(
        self,
        category: Optional[ToolCategory] = None,
        workflow_stage: Optional[str] = None,
    ) -> List[ToolDescriptor]:
        tools = list(self._tools.values())
        if category:
            tools = [t for t in tools if t.category == category]
        if workflow_stage:
            st_lower = workflow_stage.lower()
            tools = [
                t for t in tools
                if any(st_lower == ws.lower() for ws in t.workflow_stages)
            ]
        return sorted(tools, key=lambda t: t.id)

    def detect_duplicates(self) -> List[Dict[str, str]]:
        """Verify there are no duplicate normalized tool names or conflicting IDs."""
        seen: Dict[str, str] = {}
        dupes: List[Dict[str, str]] = []
        for tid, tool in self._tools.items():
            norm = tool.name.strip().lower()
            if norm in seen:
                dupes.append({"original_id": seen[norm], "duplicate_id": tid, "name": tool.name})
            else:
                seen[norm] = tid
        return dupes

    def get_workflow_matrix(self) -> Dict[str, List[str]]:
        """Map all 10 engineering workflow stages to participating tool IDs."""
        matrix: Dict[str, List[str]] = {stage: [] for stage in ENGINEERING_WORKFLOW_STAGES}
        for tool in self.list_all():
            for stage in tool.workflow_stages:
                if stage in matrix and tool.id not in matrix[stage]:
                    matrix[stage].append(tool.id)
        return matrix

    def verify_dependencies(self, required_tool_ids: List[str]) -> Dict[str, ToolStatus]:
        """Verify statuses of multiple tool dependencies."""
        statuses = {}
        for tid in required_tool_ids:
            tool = self.get(tid)
            if not tool:
                statuses[tid] = ToolStatus.UNINSTALLED
            else:
                statuses[tid] = tool.check_health()
        return statuses

    def _populate_canonical_tools(self) -> None:
        """Populate canonical system tools, engineering tools, plugins, and MCP servers."""
        canonical_tools = [
            # --- Core Runtimes & OpenClone Native Tools ---
            ToolDescriptor(
                id="tool-git",
                name="Git Version Control",
                version="2.x",
                category=ToolCategory.SYSTEM_BINARY,
                description="Distributed version control system.",
                executable_name="git",
                health_check_command=["git", "--version"],
                responsibilities=["Branch control", "Diff inspection", "Commit auditability"],
                capabilities=["diff", "status", "log", "worktree"],
                documentation_reference="docs/engineering-tools/TOOL_INTEGRATION.md",
                integration_status="OPERATIONAL",
                workflow_stages=["Implementation", "Code Review", "Validation", "Deployment"],
            ),
            ToolDescriptor(
                id="tool-python",
                name="Python 3 Runtime",
                version="3.10+",
                category=ToolCategory.SYSTEM_BINARY,
                description="Python interpreter for execution and testing.",
                executable_name="python",
                health_check_command=["python", "--version"],
                responsibilities=["Core runtime execution", "Test runner execution"],
                capabilities=["pytest", "unittest", "validate_repository"],
                documentation_reference="docs/engineering-tools/TOOL_INTEGRATION.md",
                integration_status="OPERATIONAL",
                workflow_stages=["Implementation", "Validation"],
            ),
            ToolDescriptor(
                id="tool-openclone-mcp",
                name="OpenClone MCP Server",
                version="2.0.0",
                category=ToolCategory.MCP_SERVER,
                description="Core Model Context Protocol server exposing 49+ engineering tools.",
                required_permissions=["mcp_stdio", "read_repo"],
                responsibilities=["Expose OpenClone registries, workflows, IIPD, and UI Intelligence"],
                capabilities=["49_mcp_tools", "resources", "prompts"],
                configuration={"transport": "stdio", "command": "python -m openclone.mcp"},
                documentation_reference="docs/integrations/MCP_SERVER.md",
                integration_status="OPERATIONAL",
                workflow_stages=list(ENGINEERING_WORKFLOW_STAGES),
            ),
            ToolDescriptor(
                id="tool-scrapling-crawler",
                name="Scrapling Crawler Utility",
                version="0.2.x",
                category=ToolCategory.PYTHON_PACKAGE,
                description="Resilient HTTP and headless dynamic web scraper.",
                required_permissions=["network_http", "sandbox_process"],
                install_instructions="pip install scrapling",
                documentation_reference="docs/engineering-tools/TOOL_INTEGRATION.md",
                integration_status="CONFIGURED",
                workflow_stages=["Research"],
            ),
            ToolDescriptor(
                id="tool-graphify-engine",
                name="Graphify AST Engine",
                version="0.1.x",
                category=ToolCategory.PYTHON_PACKAGE,
                description="AST parser and knowledge graph constructor.",
                required_permissions=["read_workspace_ast"],
                install_instructions="pip install networkx tree-sitter",
                documentation_reference="docs/architecture/ENGINEERING_INTELLIGENCE_CORE.md",
                integration_status="OPERATIONAL",
                workflow_stages=["Architecture", "Implementation", "Code Review"],
            ),
            ToolDescriptor(
                id="tool-rea-disassembler",
                name="REA Binary Analyzer",
                version="0.1.x",
                category=ToolCategory.CLI,
                description="Reverse engineering inspection and control flow extraction.",
                required_permissions=["execute_binary", "sandbox_process", "authorization_digest"],
                documentation_reference="docs/engineering-tools/SECURITY_GUIDELINES.md",
                integration_status="CONFIGURED",
                workflow_stages=["Architecture", "Validation"],
            ),
            ToolDescriptor(
                id="tool-mermaid-cli",
                name="Mermaid CLI Renderer",
                version="10.x",
                category=ToolCategory.NODE_PACKAGE,
                description="Converts Mermaid diagram markdown to SVG/PNG raster graphics.",
                executable_name="mmdc",
                health_check_command=["mmdc", "--version"],
                install_instructions="npm install -g @mermaid-js/mermaid-cli",
                documentation_reference="docs/engineering-tools/TOOL_INTEGRATION.md",
                integration_status="CONFIGURED",
                workflow_stages=["Architecture", "Documentation"],
            ),
            # --- Engineering Tools Registry (Planning, AI Dev, Code Quality, Browser, MCP) ---
            ToolDescriptor(
                id="tool-gsd-core",
                name="GSD Core",
                version="skill-suite",
                category=ToolCategory.PLANNING,
                description="Get Shit Done (GSD) structured planning, research, wave execution, and verification skill suite.",
                responsibilities=["Phase roadmapping", "Plan checking", "Nyquist validation", "Verification audits"],
                capabilities=["gsd-plan-phase", "gsd-execute-phase", "gsd-verify-work", "gsd-code-review"],
                install_instructions="Provided natively in user Antigravity skills (~/.gemini/config/skills/gsd-*)",
                configuration={"skills_dir": "~/.gemini/config/skills/gsd-*", "requires_auth": False},
                dependencies=["git", "python>=3.10"],
                required_permissions=["read_workspace", "plan_generation"],
                documentation_reference="docs/engineering-tools/ENGINEERING_SKILLS.md",
                integration_status="CONFIGURED",
                workflow_stages=["Research", "Requirements", "Architecture", "Planning", "Validation"],
            ),
            ToolDescriptor(
                id="tool-antigravity",
                name="Google Antigravity IDE",
                version="1.5.20",
                category=ToolCategory.AI_DEVELOPMENT,
                description="Autonomous multi-agent IDE platform hosting MCP servers, plugins, rules, skills, and subagents.",
                responsibilities=["Host orchestration", "Plugin & MCP hosting", "Sandbox & approval governance"],
                capabilities=["mcp_host", "skills_runtime", "subagent_delegation", "plugin_accounts"],
                install_instructions="Install Google Antigravity Desktop / CLI (agy 1.5.20 verified installed)",
                configuration={"global_config": "~/.gemini/antigravity/", "workspace_config": ".agent/ / .gemini/"},
                dependencies=[],
                required_permissions=["host_ide_control", "mcp_stdio", "mcp_http"],
                documentation_reference="docs/engineering-tools/ANTIGRAVITY_SETUP.md",
                integration_status="OPERATIONAL",
                workflow_stages=list(ENGINEERING_WORKFLOW_STAGES),
            ),
            ToolDescriptor(
                id="tool-roo-code",
                name="Roo Code",
                version="external",
                category=ToolCategory.AI_DEVELOPMENT,
                description="Autonomous VS Code AI coding agent compatible with OpenClone MCP & custom mode prompts.",
                responsibilities=["IDE code editing via OpenClone MCP", "Custom orchestrator/architect modes"],
                capabilities=["mcp_client", "custom_modes", "workspace_edits"],
                install_instructions="Install Roo Code VS Code extension; connect OpenClone MCP via .roo/mcp.json",
                configuration={"config_path": ".roo/mcp.json", "mode_rules": ".roorules"},
                dependencies=["vscode>=1.85"],
                required_permissions=["mcp_stdio", "workspace_read_write"],
                documentation_reference="docs/engineering-tools/AI_CODING_AGENTS.md",
                integration_status="DISCOVERED",
                workflow_stages=["Implementation", "Documentation"],
                metadata={"installed_locally": False, "verification_note": "Compatible external VS Code extension; not installed locally"},
            ),
            ToolDescriptor(
                id="tool-ponytail",
                name="Ponytail",
                version="ultra-default",
                category=ToolCategory.CODE_QUALITY,
                description="Minimal-diff engineering discipline preventing speculative bloat and over-engineering.",
                responsibilities=["Audit code diffs", "Reject speculative abstractions", "Preserve concise patches"],
                capabilities=["ponytail-audit", "ponytail-debt", "ponytail-review", "ponytail-gain"],
                install_instructions="Configured locally in ~/.gemini/config/skills/ponytail-* + openclone.skills.ponytail_adapter",
                configuration={"skills_dir": "~/.gemini/config/skills/ponytail-*", "adapter": "openclone.skills.ponytail_adapter"},
                dependencies=["python>=3.10"],
                required_permissions=["read_workspace", "audit_diff"],
                documentation_reference="docs/engineering-tools/ENGINEERING_SKILLS.md",
                integration_status="OPERATIONAL",
                workflow_stages=["Implementation", "Code Review"],
            ),
            ToolDescriptor(
                id="tool-chrome-devtools-mcp",
                name="Chrome DevTools MCP",
                version="1.10.1",
                category=ToolCategory.BROWSER_ENGINEERING,
                description="Chrome DevTools & Puppeteer MCP plugin for DOM, LCP performance, memory leak, and accessibility audits.",
                responsibilities=["Live DOM & style inspection", "Core Web Vitals (LCP) profiling", "WCAG accessibility debugging"],
                capabilities=["a11y-debugging", "debug-optimize-lcp", "memory-leak-debugging", "cookie-debugging"],
                install_instructions="Installed via ~/.gemini/config/plugins/chrome-devtools-plugin (Apache-2.0)",
                configuration={"plugin_dir": "~/.gemini/config/plugins/chrome-devtools-plugin", "mcp_bridge": "chrome-devtools-mcp"},
                dependencies=["google-chrome", "node>=18"],
                required_permissions=["browser_devtools", "dom_inspect", "network_trace"],
                documentation_reference="docs/engineering-tools/BROWSER_AUTOMATION.md",
                integration_status="CONFIGURED",
                workflow_stages=["Browser Testing", "Validation"],
            ),
            ToolDescriptor(
                id="tool-playwright-cli",
                name="Playwright CLI",
                version="skill-bound",
                category=ToolCategory.BROWSER_ENGINEERING,
                description="Cross-browser headless/headed E2E browser automation and regression suite runner.",
                responsibilities=["E2E user flow execution", "Cross-viewport layout assertions", "Screenshot evidence"],
                capabilities=["playwright-cli", "e2e_navigation", "visual_regression"],
                install_instructions="npm install -D @playwright/test && npx playwright install (skill verified in ~/.gemini/config/skills/playwright-cli)",
                configuration={"skill_path": "~/.gemini/config/skills/playwright-cli/SKILL.md"},
                dependencies=["node>=18"],
                required_permissions=["browser_launch", "test_runner"],
                documentation_reference="docs/engineering-tools/BROWSER_AUTOMATION.md",
                integration_status="CONFIGURED",
                workflow_stages=["Browser Testing", "Validation"],
            ),
            ToolDescriptor(
                id="tool-21st-dev",
                name="21st.dev MCP",
                version="mcp-configured",
                category=ToolCategory.MCP_SERVER,
                description="UI component inspiration, React/shadcn search, theme lookup, and UI video block MCP server.",
                responsibilities=["Search UI inspiration/themes/components", "Fetch non-slop React component references"],
                capabilities=["search", "get_component", "get_theme", "get_inspiration", "search_logo"],
                install_instructions="Configured as lazy MCP server '21st' in Antigravity IDE",
                configuration={"mcp_server": "21st", "requires_auth": "api_key_via_plugin_host"},
                dependencies=["react", "tailwindcss"],
                required_permissions=["mcp_tool_call", "network_https"],
                documentation_reference="docs/engineering-tools/MCP_SERVERS.md",
                integration_status="CONFIGURED",
                workflow_stages=["Research", "Implementation"],
            ),
            ToolDescriptor(
                id="tool-context7",
                name="Context7 MCP",
                version="mcp-verified",
                category=ToolCategory.MCP_SERVER,
                description="Version-aware library and SDK documentation resolver (`resolve-library-id`, `query-docs`).",
                responsibilities=["Resolve canonical library IDs", "Fetch up-to-date framework & SDK API documentation"],
                capabilities=["resolve-library-id", "query-docs"],
                install_instructions="Configured as lazy MCP server 'context7' in Antigravity IDE (live call verified)",
                configuration={"mcp_server": "context7", "tools": ["resolve-library-id", "query-docs"]},
                dependencies=[],
                required_permissions=["mcp_tool_call", "network_https"],
                documentation_reference="docs/engineering-tools/MCP_SERVERS.md",
                integration_status="OPERATIONAL",
                workflow_stages=["Research", "Architecture", "Implementation", "Documentation"],
            ),
            ToolDescriptor(
                id="tool-shadcn-mcp",
                name="shadcn MCP",
                version="mcp-configured",
                category=ToolCategory.MCP_SERVER,
                description="shadcn registry MCP server for inspecting registries, component examples, and add commands.",
                responsibilities=["Search shadcn registries", "Inspect component dependencies & audit checklists"],
                capabilities=["get_project_registries", "search_items_in_registries", "get_add_command_for_items", "get_audit_checklist"],
                install_instructions="Configured as lazy MCP server 'shadcn' in Antigravity IDE (requires components.json in project)",
                configuration={"mcp_server": "shadcn", "project_requirement": "components.json"},
                dependencies=["tailwindcss", "react"],
                required_permissions=["mcp_tool_call", "read_workspace"],
                documentation_reference="docs/engineering-tools/MCP_SERVERS.md",
                integration_status="CONFIGURED",
                workflow_stages=["Implementation"],
            ),
            ToolDescriptor(
                id="tool-coderabbit",
                name="CodeRabbit",
                version="1.4.0",
                category=ToolCategory.CODE_QUALITY,
                description="Hosted MCP + local review plugin for PR review, security findings, triage, and autofix.",
                responsibilities=["Automated code/PR review", "Security Deep Scan triage", "Validated fix guidance"],
                capabilities=["coderabbit-review", "coderabbit-autofix", "coderabbit-config", "coderabbit-secure", "connection_status"],
                install_instructions="Installed at ~/.gemini/config/plugins/coderabbit; OAuth authenticated HTTP MCP https://mcp.coderabbit.ai/",
                configuration={"mcp_url": "https://mcp.coderabbit.ai/", "transport": "http", "oauth_connected": True},
                dependencies=["git"],
                required_permissions=["mcp_http", "oauth_user_consent"],
                documentation_reference="docs/integrations/INTEGRATION_ARCHITECTURE.md",
                integration_status="OPERATIONAL",
                workflow_stages=["Code Review", "Validation"],
            ),
            ToolDescriptor(
                id="tool-ralph-loop",
                name="Ralph Loop",
                version="MIT-plugin",
                category=ToolCategory.WORKFLOW_ORCHESTRATION,
                description="Bounded self-referential iteration loop controlled by Stop hook & completion promise tag.",
                responsibilities=["Bounded iterative fix-and-test cycles", "Prevent infinite loops via maxIterations"],
                capabilities=["ralph-stop-hook", "ralph-loop-state-json", "completion_promise_gate"],
                install_instructions="Installed at ~/.gemini/config/plugins/ralph-loop",
                configuration={"state_dir": "~/.gemini/antigravity/ralph-loop-state/<conversationId>.json", "default_max_iterations": 10},
                dependencies=[],
                required_permissions=["stop_hook_execution", "state_file_rw"],
                documentation_reference="docs/integrations/INTEGRATION_ARCHITECTURE.md",
                integration_status="CONFIGURED",
                workflow_stages=["Implementation", "Validation"],
            ),
            ToolDescriptor(
                id="tool-conductor",
                name="Conductor",
                version="0.3.0",
                category=ToolCategory.WORKFLOW_ORCHESTRATION,
                description="Spec-Driven Development (SDD) workflow orchestrator managing tracks, plans, and sequential questions.",
                responsibilities=["Project SDD initialization", "Track specification & plan creation", "Status tracking"],
                capabilities=["conductor-setup", "conductor-new-track", "conductor-implement", "conductor-status", "conductor-review", "conductor-revert"],
                install_instructions="Installed at ~/.gemini/config/plugins/conductor (v0.3.0)",
                configuration={"workspace_dir": "conductor/", "rule": "conductor_antigravity.md"},
                dependencies=["git"],
                required_permissions=["read_write_conductor_dir", "interactive_ask_question"],
                documentation_reference="docs/integrations/INTEGRATION_ARCHITECTURE.md",
                integration_status="CONFIGURED",
                workflow_stages=["Requirements", "Planning", "Implementation", "Code Review"],
            ),
            ToolDescriptor(
                id="tool-mobbin",
                name="Mobbin",
                version="1.5.0",
                category=ToolCategory.DESIGN_RESEARCH,
                description="600,000+ real app UI screen & flow reference plugin and streamable HTTP MCP.",
                responsibilities=["Screen/flow pattern discovery", "Competitive UI reference curation (non-cloning)"],
                capabilities=["search_screens", "search_flows", "search_sections", "list_collections"],
                install_instructions="Installed at ~/.gemini/config/plugins/mobbin (v1.5.0); requires paid Mobbin MCP plan",
                configuration={"mcp_url": "https://api.mobbin.com/mcp", "transport": "streamable-http"},
                dependencies=[],
                required_permissions=["mcp_http", "paid_plan_auth"],
                documentation_reference="docs/integrations/INTEGRATION_ARCHITECTURE.md",
                integration_status="DEGRADED",
                workflow_stages=["Research", "Architecture"],
                metadata={"plan_status": "Mobbin MCP requires a paid plan (verified via list_collections refusal)"},
            ),
        ]
        for t in canonical_tools:
            self.register(t)
