"""OpenClone Global Capability Map.

Single source of truth tracking all framework capabilities, owning modules,
dependencies, test coverage, and verification maturities under OC-UMEO-007 Section 13.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.orchestration.models import ComponentMaturity, GlobalCapability

logger = logging.getLogger("openclone.orchestration.capability_map")


class GlobalCapabilityMap:
    """Master registry and capability status tracker."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self._capabilities: Dict[str, GlobalCapability] = {}
        self._initialize_canonical_capabilities()

    def _initialize_canonical_capabilities(self) -> None:
        """Register the canonical framework capabilities across all 12 domains."""
        caps = [
            # 1. Project Intelligence & Planning
            GlobalCapability(
                capability_id="CAP-PIA-001",
                name="Project Intelligence Architect (Sets A-D)",
                owning_module="src.openclone.intelligence.project_intelligence",
                owning_agent="project-intelligence-architect",
                supporting_agents=["principal-architect", "product-architect"],
                dependencies=["src.openclone.intelligence.clarification"],
                related_schemas=["framework/schemas/work-unit.schema.json"],
                runtime_interfaces=["execute_new", "execute_defined", "execute_evolution"],
                tests=["tests/test_project_intelligence_architect.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-PLAN-001",
                name="Topological Plan Builder & DAG Generator",
                owning_module="src.openclone.planning.builder",
                owning_agent="orchestrator",
                supporting_agents=["principal-architect"],
                dependencies=["src.openclone.runtime.workforce"],
                related_schemas=["framework/schemas/work-unit.schema.json"],
                runtime_interfaces=["build_plan", "topo"],
                tests=["tests/test_plan_builder.py", "tests/test_planner_agent.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-CLARIF-001",
                name="Socratic Clarification Engine",
                owning_module="src.openclone.intelligence.clarification",
                owning_agent="product-requirements-agent",
                supporting_agents=["orchestrator"],
                dependencies=[],
                related_schemas=[],
                runtime_interfaces=["analyze_requirements", "record_answer"],
                tests=["tests/test_socratic_clarification.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),

            # 2. Universal Product Blueprint & Design
            GlobalCapability(
                capability_id="CAP-BLUEPRINT-001",
                name="Universal Product Blueprint Generator",
                owning_module="src.openclone.blueprint.orchestrator",
                owning_agent="product-architect",
                supporting_agents=["ui-designer", "frontend-agent"],
                dependencies=["src.openclone.frontend.design_system"],
                related_schemas=["framework/schemas/completion-report.schema.json"],
                runtime_interfaces=["generate_product_blueprint"],
                tests=["tests/test_universal_product_blueprint.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-BRANDING-001",
                name="Project Identity & Asset Generation System (PIAGS)",
                owning_module="src.openclone.identity.orchestrator",
                owning_agent="ui-designer",
                supporting_agents=["product-architect"],
                dependencies=["src.openclone.branding.geometry", "src.openclone.branding.color"],
                related_schemas=[],
                runtime_interfaces=["generate_project_identity"],
                tests=["tests/test_project_identity_asset_generation.py", "tests/test_lebis.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),

            # 3. Engineering & Architecture
            GlobalCapability(
                capability_id="CAP-ENG-001",
                name="Universal Engineering Intelligence (155 Disciplines)",
                owning_module="src.openclone.engineering.manager",
                owning_agent="principal-architect",
                supporting_agents=["backend-agent", "database-agent", "security-agent"],
                dependencies=["src.openclone.integrations.capabilities", "src.openclone.engineering.disciplines"],
                related_schemas=["framework/schemas/engineering-knowledge.schema.json"],
                runtime_interfaces=["EngineeringIntelligenceSystem", "solve_problem"],
                tests=["tests/test_universal_engineering_intelligence_upgrade.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-SYS-001",
                name="System Design Decision & Capacity Dimensioning Engine",
                owning_module="src.openclone.system_design.capacity",
                owning_agent="principal-architect",
                supporting_agents=["backend-agent"],
                dependencies=[],
                related_schemas=[],
                runtime_interfaces=["CapacityEstimator", "estimate"],
                tests=["tests/test_system_design_communication.py", "tests/test_diagram_generator.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),

            # 4. Security & Governance
            GlobalCapability(
                capability_id="CAP-SEC-001",
                name="STRIDE Threat Modeling & Security Firewall",
                owning_module="src.openclone.security.threat_model",
                owning_agent="security-agent",
                supporting_agents=["independent-verifier-agent"],
                dependencies=["src.openclone.security.env"],
                related_schemas=["security/policies/release-gate.json"],
                runtime_interfaces=["STRIDEThreatModeler", "evaluate"],
                tests=["tests/test_advanced_security_firewall.py", "tests/test_security_governance.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-BOUND-001",
                name="Fail-Closed Phase 0 Execution Boundary Enforcement",
                owning_module="src.openclone.planning.agent",
                owning_agent="orchestrator",
                supporting_agents=["independent-verifier-agent"],
                dependencies=[],
                related_schemas=[],
                runtime_interfaces=["plan_and_execute"],
                tests=["tests/test_phase0_boundary_policy.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),

            # 5. Cloud, DevOps & Readiness
            GlobalCapability(
                capability_id="CAP-DEVOPS-001",
                name="Universal Cloud & Infrastructure Intelligence",
                owning_module="src.openclone.devops.orchestrator",
                owning_agent="devops-release-agent",
                supporting_agents=["backend-agent"],
                dependencies=["src.openclone.devops.readiness"],
                related_schemas=[],
                runtime_interfaces=["generate_devops_package", "evaluate_readiness"],
                tests=["tests/test_universal_devops_deployment.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),

            # 6. Autonomous Systems & Quality
            GlobalCapability(
                capability_id="CAP-AUTO-001",
                name="Autonomous Self-Evolution & Mutation Engine",
                owning_module="src.openclone.autonomous.engine",
                owning_agent="orchestrator",
                supporting_agents=["test-qa-agent"],
                dependencies=["src.openclone.autonomous.policies", "src.openclone.loop.engine"],
                related_schemas=[],
                runtime_interfaces=["AutonomousExecutionEngine", "run", "execute_request", "_inspect"],
                tests=["tests/test_autonomous_execution.py", "tests/test_autonomous_real_modification.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-QA-001",
                name="Mathematical Quality Evaluator & Test Generator",
                owning_module="src.openclone.quality.evaluator",
                owning_agent="test-qa-agent",
                supporting_agents=["independent-verifier-agent"],
                dependencies=[],
                related_schemas=[],
                runtime_interfaces=["QualityEvaluator", "evaluate", "evaluate_codebase"],
                tests=["tests/test_quality_evaluator.py", "tests/test_quality_evaluator_math.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),

            # 7. Persistent Memory & Ledger
            GlobalCapability(
                capability_id="CAP-MEM-001",
                name="Episodic Memory Vault & Cryptographic Audit Ledger",
                owning_module="src.openclone.memory.manager",
                owning_agent="orchestrator",
                supporting_agents=["security-agent"],
                dependencies=["src.openclone.runtime.workforce"],
                related_schemas=["framework/schemas/memory-record.schema.json"],
                runtime_interfaces=["MemoryManager", "store_record", "close"],
                tests=["tests/test_memory_intelligence.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),

            # 8. Multi-IDE Gateway & Adapters
            GlobalCapability(
                capability_id="CAP-GATEWAY-001",
                name="Multi-IDE Gateway & Headless MCP Dispatcher",
                owning_module="src.openclone.integrations.gateway",
                owning_agent="orchestrator",
                supporting_agents=["integration-agent"],
                dependencies=["src.openclone.integrations.capabilities"],
                related_schemas=[],
                runtime_interfaces=["IntegrationGateway", "evaluate_policy", "execute"],
                tests=["tests/test_mcp_server.py", "tests/test_universal_ai_connector.py"],
                maturity=ComponentMaturity.VERIFIED,
                integration_status="CONNECTED",
            ),

            # 9. Reverse Engineering, Harness Engineering, Loop Engineering, Verification & Unified CLI
            GlobalCapability(
                capability_id="CAP-REV-001",
                name="Polyglot Reverse Engineering Engine",
                description="Static and authorized runtime codebase discovery, AST/import/SQL/API/security reconstruction.",
                specification_ref="docs/engineering-coverage/SPECIFICATIONS/52-reverse-engineering.md",
                owning_module="src.openclone.reverse_engineering.engine",
                owning_agent="reverse-engineering-agent",
                supporting_agents=["lead-repository", "security-agent"],
                dependencies=["src.openclone.reverse_engineering.inspectors"],
                required_skills=["reverse-engineering"],
                required_tools=["python", "ast"],
                runtime_interfaces=["ReverseEngineeringEngine", "analyze"],
                tests=["tests/test_reverse_engineering.py", "tests/test_reverse_engineering_level2.py"],
                maturity=ComponentMaturity.OPERATIONAL,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-VERIF-001",
                name="Independent Evidence & Loop Verification",
                description="Executes non-silent test/syntax checks and ledger hash-chain audits.",
                specification_ref="docs/engineering-coverage/SPECIFICATIONS/50-harness-engineering.md",
                owning_module="src.openclone.loop.verification",
                owning_agent="independent-verifier-agent",
                supporting_agents=["test-qa-agent", "lead-testing-quality"],
                dependencies=["src.openclone.runtime.workforce"],
                required_skills=["harness-engineering"],
                required_tools=["python", "pytest"],
                runtime_interfaces=["LoopVerifier", "run_command"],
                tests=["tests/test_engineering_architecture_upgrade.py"],
                maturity=ComponentMaturity.OPERATIONAL,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-HARNESS-001",
                name="Unified Harness Execution & Sandbox Engine",
                description="Sandboxed command execution, policy boundaries, context budgeting, quality gates, and crash recovery.",
                specification_ref="docs/engineering-coverage/SPECIFICATIONS/50-harness-engineering.md",
                owning_module="src.openclone.harness.engine",
                owning_agent="harness-engineering-agent",
                supporting_agents=["security-agent", "lead-workforce"],
                dependencies=["src.openclone.runtime.workforce", "src.openclone.quality.evaluator"],
                capability_dependencies=["CAP-VERIF-001"],
                required_skills=["harness-engineering", "saas-security-baseline"],
                required_tools=["python", "git"],
                runtime_interfaces=["HarnessEngine", "run_sandboxed_command", "run_controlled_loop"],
                tests=["tests/test_engineering_architecture_upgrade.py"],
                maturity=ComponentMaturity.OPERATIONAL,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-LOOP-001",
                name="Bounded Loop Execution & Controlled Repair Engine",
                description="PLAN->EXECUTE->OBSERVE->TEST->ANALYZE->REPAIR->REVERIFY->COMPLETE feedback loop with budgets and rollback.",
                specification_ref="docs/engineering-coverage/SPECIFICATIONS/49-loop-engineering.md",
                owning_module="src.openclone.loop.engine",
                owning_agent="loop-engineering-agent",
                supporting_agents=["lead-debugging", "independent-verifier-agent"],
                dependencies=["src.openclone.loop.controller", "src.openclone.loop.verification"],
                capability_dependencies=["CAP-VERIF-001", "CAP-HARNESS-001"],
                required_skills=["loop-engineering"],
                required_tools=["python", "pytest", "tool-ralph-loop"],
                runtime_interfaces=["LoopEngine", "execute_loop"],
                tests=["tests/test_engineering_architecture_upgrade.py"],
                maturity=ComponentMaturity.OPERATIONAL,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-CLI-001",
                name="Unified OpenClone & AISDF CLI Dispatcher",
                description="Central package entrypoint exposing init, inspect, reverse-analyze, plan, approve, build, test, verify, release, doctor, config, and runtime.",
                specification_ref="README.md",
                owning_module="src.openclone.cli",
                owning_agent="orchestrator",
                supporting_agents=["lead-dev-env"],
                dependencies=["src.openclone.runtime.workforce", "src.openclone.autonomous.cli"],
                capability_dependencies=["CAP-REV-001", "CAP-HARNESS-001", "CAP-LOOP-001"],
                required_skills=[],
                required_tools=["python"],
                runtime_interfaces=["main", "build_cli_parser"],
                tests=["tests/test_engineering_architecture_upgrade.py"],
                maturity=ComponentMaturity.OPERATIONAL,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-ROUTING-001",
                name="Engineering Task Routing, Collaboration & Gap Intelligence",
                description="Maps requirements across 20 departments, roles, skills, technologies, tools, and specialist agents with validation & gap analysis.",
                specification_ref="docs/architecture/ENGINEERING_INTELLIGENCE_CORE.md",
                owning_module="src.openclone.engineering.service",
                owning_agent="orchestrator",
                supporting_agents=["lead-engineering", "independent-verifier-agent"],
                dependencies=["src.openclone.engineering.task_routing", "src.openclone.engineering.validation"],
                capability_dependencies=["CAP-ENG-001", "CAP-REV-001", "CAP-HARNESS-001", "CAP-LOOP-001"],
                required_skills=["universal-project-intelligence", "agent-engineering"],
                required_tools=["python", "git"],
                runtime_interfaces=["EngineeringIntelligenceService", "classify_and_route", "validate_capabilities", "analyze_gaps"],
                tests=["tests/test_engineering_intelligence_complete.py"],
                maturity=ComponentMaturity.OPERATIONAL,
                integration_status="CONNECTED",
            ),
            GlobalCapability(
                capability_id="CAP-EI-STORE-001",
                name="Engineering Knowledge Graph & SQLite Persistence",
                description="Relational Knowledge Graph (BELONGS_TO..VERIFIED_BY) backed by schema-versioned SQLite storage.",
                specification_ref="docs/architecture/ENGINEERING_INTELLIGENCE_CORE.md",
                owning_module="src.openclone.engineering.graph",
                owning_agent="lead-knowledge",
                supporting_agents=["lead-database"],
                dependencies=["src.openclone.engineering.persistence"],
                capability_dependencies=["CAP-ROUTING-001"],
                required_skills=["database-engineering"],
                required_tools=["python"],
                runtime_interfaces=["KnowledgeGraphEngine", "build_ecosystem_graph", "validate_graph_consistency"],
                tests=["tests/test_engineering_intelligence_complete.py"],
                maturity=ComponentMaturity.OPERATIONAL,
                integration_status="CONNECTED",
            ),
        ]
        for c in caps:
            self._capabilities[c.capability_id] = c

    def register_capability(self, cap: GlobalCapability) -> None:
        self._capabilities[cap.capability_id] = cap

    def get_capability(self, capability_id: str) -> Optional[GlobalCapability]:
        return self._capabilities.get(capability_id)

    def list_capabilities(self, maturity: Optional[ComponentMaturity] = None) -> List[GlobalCapability]:
        if maturity:
            return [c for c in self._capabilities.values() if c.maturity == maturity]
        return list(self._capabilities.values())

    def validate_capability_health(self, capability_id: str, visited: Optional[set] = None) -> Dict[str, Any]:
        """Verify live module importability, interfaces, specs, test files, and upstream capability dependencies."""
        import importlib

        cap = self.get_capability(capability_id)
        if not cap:
            return {"capability_id": capability_id, "healthy": False, "status": "MISSING", "reasons": ["Unregistered capability ID."]}

        seen = visited or set()
        if capability_id in seen:
            return {"capability_id": capability_id, "healthy": False, "status": "BROKEN", "reasons": ["Circular capability dependency detected."]}
        seen = seen | {capability_id}

        reasons: List[str] = []
        if cap.maturity in (ComponentMaturity.BROKEN, ComponentMaturity.DEPRECATED):
            reasons.append(f"Capability marked {cap.maturity.value}.")

        # 1. Verify module imports and runtime symbols actually exist (not import-only stubs)
        try:
            mod = importlib.import_module(cap.owning_module)
            for iface in cap.runtime_interfaces:
                found = hasattr(mod, iface)
                if not found:
                    # Also check exported classes inside module
                    for obj in vars(mod).values():
                        if isinstance(obj, type) and hasattr(obj, iface):
                            found = True
                            break
                if not found:
                    reasons.append(f"Missing runtime interface '{iface}' in {cap.owning_module}.")
        except Exception as exc:
            reasons.append(f"Failed importing module '{cap.owning_module}': {exc}")

        framework_root = Path(__file__).resolve().parents[3]

        # 2. Verify test evidence files exist (check workspace root or OpenClone framework root)
        for rel_test in cap.tests:
            if not (self.workspace_root / rel_test).exists() and not (framework_root / rel_test).exists():
                reasons.append(f"Missing test file: {rel_test}")

        # 3. Verify specification document exists when declared
        if cap.specification_ref:
            if not (self.workspace_root / cap.specification_ref).exists() and not (framework_root / cap.specification_ref).exists():
                reasons.append(f"Missing specification_ref: {cap.specification_ref}")

        # 4. Validate upstream capability dependencies
        for dep_id in cap.capability_dependencies:
            dep_check = self.validate_capability_health(dep_id, visited=seen)
            if not dep_check["healthy"]:
                reasons.append(f"Dependency '{dep_id}' is not operational: {'; '.join(dep_check['reasons'])}")

        healthy = len(reasons) == 0
        cap.health_status = "HEALTHY" if healthy else "BROKEN"
        if not healthy and cap.maturity == ComponentMaturity.OPERATIONAL:
            cap.maturity = ComponentMaturity.BROKEN
        return {
            "capability_id": capability_id,
            "healthy": healthy,
            "status": cap.maturity.value,
            "health_status": cap.health_status,
            "reasons": reasons,
        }

    def audit_all_capabilities(self) -> Dict[str, Any]:
        """Perform a complete automated verification audit across all registered capabilities."""
        total = len(self._capabilities)
        verified = sum(
            1 for c in self._capabilities.values()
            if c.maturity in (ComponentMaturity.VERIFIED, ComponentMaturity.OPERATIONAL)
        )
        operational = sum(1 for c in self._capabilities.values() if c.maturity == ComponentMaturity.OPERATIONAL)
        connected = sum(1 for c in self._capabilities.values() if c.integration_status == "CONNECTED")
        dep_results = {cid: self.validate_capability_health(cid) for cid in self._capabilities}
        broken = [cid for cid, res in dep_results.items() if not res["healthy"]]

        return {
            "total_capabilities": total,
            "verified_capabilities": verified,
            "operational_capabilities": operational,
            "connected_capabilities": connected,
            "broken_capabilities": broken,
            "verification_rate": (verified / total * 100.0) if total > 0 else 0.0,
            "dependency_validation": dep_results,
            "capabilities": [c.to_dict() for c in self._capabilities.values()],
        }
