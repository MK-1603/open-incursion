"""Authoritative MasterOrchestrator bridging Planning, Memory, Review, MCP, Providers, and Monitoring.

Python 3.10+ standard library only.
"""

from __future__ import annotations

import copy
import threading
from pathlib import Path
from typing import Any

from src.debugger import MasterDebugger
from src.security import SecurityReviewEngine
from src.security.rbac_debugger import RbacDebugger

from src.open_incursion.config.urls import UrlConfig
from src.open_incursion.mcp.client_manager import McpClientManager
from src.open_incursion.mcp.core_server import OpenIncursionCoreMcpServer
from src.open_incursion.mcp.gateway import ToolExecutionGateway
from src.open_incursion.mcp.server_registry import McpServerRegistry
from src.open_incursion.memory.engine import (
    ApprovalState,
    EvidenceClassification,
    MemoryCategory,
    MemoryEngine,
    RelationType,
)
from src.open_incursion.monitoring.events import RealtimeEventPublisher
from src.open_incursion.planning.engine import (
    AiIdeHandoffPackager,
    ApprovedImplementationPlan,
    PlanningEngine,
    PlanningMode,
)
from src.open_incursion.providers.router import (
    AiProviderRegistry,
    AiTaskRouter,
    RoutingRequest,
)
from src.open_incursion.review.independent import IndependentReviewEngine
from src.open_incursion.security.policy import AuditLogger, CredentialManager, PolicyEngine


class MasterOrchestrator:
    """Central coordinator for Open Incursion's planning, memory, review, MCP, and AI provider subsystems."""

    def __init__(
        self,
        *,
        memory_engine: MemoryEngine | None = None,
        planning_engine: PlanningEngine | None = None,
        review_engine: IndependentReviewEngine | None = None,
        handoff_packager: AiIdeHandoffPackager | None = None,
        provider_registry: AiProviderRegistry | None = None,
        provider_router: AiTaskRouter | None = None,
        mcp_registry: McpServerRegistry | None = None,
        mcp_manager: McpClientManager | None = None,
        core_mcp_server: OpenIncursionCoreMcpServer | None = None,
        tool_gateway: ToolExecutionGateway | None = None,
        event_publisher: RealtimeEventPublisher | None = None,
        policy_engine: PolicyEngine | None = None,
        audit_logger: AuditLogger | None = None,
        credential_manager: CredentialManager | None = None,
        url_config: UrlConfig | None = None,
    ) -> None:
        self._lock = threading.RLock()
        self.memory = memory_engine or MemoryEngine()
        self.planning = planning_engine or PlanningEngine()
        self.review = review_engine or IndependentReviewEngine()
        self.handoff_packager = handoff_packager or AiIdeHandoffPackager()

        self.credential_manager = credential_manager or CredentialManager()
        self.audit_logger = audit_logger or AuditLogger(credential_manager=self.credential_manager)
        self.policy_engine = policy_engine or PolicyEngine(audit_logger=self.audit_logger)

        self.provider_registry = provider_registry or AiProviderRegistry()
        self.provider_router = provider_router or AiTaskRouter(self.provider_registry)

        self.mcp_registry = mcp_registry or McpServerRegistry(credential_manager=self.credential_manager)
        self.mcp_manager = mcp_manager or McpClientManager(
            registry=self.mcp_registry,
            credential_manager=self.credential_manager,
            audit_logger=self.audit_logger,
        )
        self.core_mcp_server = core_mcp_server or OpenIncursionCoreMcpServer(
            policy_engine=self.policy_engine,
            audit_logger=self.audit_logger,
            server_registry=self.mcp_registry,
        )
        self.tool_gateway = tool_gateway or ToolExecutionGateway(
            client_manager=self.mcp_manager,
            policy_engine=self.policy_engine,
            audit_logger=self.audit_logger,
        )
        self.event_publisher = event_publisher or RealtimeEventPublisher()
        self.url_config = url_config or UrlConfig()
        self.workspace_root = Path.cwd().resolve()
        self.security_review = SecurityReviewEngine(workspace_root=self.workspace_root)
        self.rbac_debugger = RbacDebugger()
        self.debugger = MasterDebugger(workspace_root=self.workspace_root)

        # plan_id -> ApprovedImplementationPlan
        self._plans: dict[str, ApprovedImplementationPlan] = {}
        # plan_id -> memory record_id
        self._plan_memory_ids: dict[str, str] = {}

    def _emit(self, event_type: str, payload: dict[str, Any]) -> None:
        if self.event_publisher is not None:
            self.event_publisher.publish(event_type, "master_orchestrator", payload)

    def _sync_core_mcp_project(self, project_id: str, plan: ApprovedImplementationPlan) -> None:
        """Expose read-only planning state through OpenIncursionCoreMcpServer."""
        reqs = self.memory.get_requirements(project_id=project_id)
        artifacts = self.memory.list_artifacts(project_id=project_id)
        self.core_mcp_server.register_project(
            project_id,
            {
                "project_id": project_id,
                "title": plan.title,
                "mode": plan.mode.value,
                "project_type": plan.project_type,
                "approval_status": plan.approval_status.value,
                "plan_id": plan.plan_id,
                "stages": plan.stages_completed,
                "requirements": reqs,
                "artifacts": artifacts,
            },
        )

    def execute_planning(
        self,
        *,
        project_id: str,
        mode: str = "new_project",
        title: str = "Untitled Project",
        description: str = "",
        project_type: str = "web_app",
        target_path: str | None = None,
        requirements: list[str] | None = None,
        author: str = "system",
    ) -> dict[str, Any]:
        """Execute planning in one of the 3 modes, persist to MemoryEngine, and sync Core MCP."""
        self.planning.assert_planning_only("plan_execute")

        prior_records = self.memory.search(project_id=project_id, limit=25)
        prior_context = [r.to_dict() for r in prior_records]

        routing_decision = self.provider_router.route(
            RoutingRequest(
                task_category="planning",
                required_capabilities=("reasoning",),
            )
        )

        plan = self.planning.execute(
            project_id=project_id,
            mode=PlanningMode(mode),
            title=title,
            description=description,
            project_type=project_type,
            target_path=target_path,
            requirements=requirements,
            prior_context=prior_context,
            read_only=True,
        )

        # Persist plan and requirements into MemoryEngine as PROPOSED
        plan_record = self.memory.create_record(
            project_id=project_id,
            category=MemoryCategory.AGENT_OUTPUTS,
            title=f"Implementation Plan: {title}",
            summary=f"{plan.section_count}-section plan ({plan.mode.value})",
            content=plan.to_markdown(),
            evidence_type=EvidenceClassification.AGENT_INTERPRETATION,
            approval_state=ApprovalState.PROPOSED,
            topic_key=f"plan:{plan.plan_id}",
            author=author,
            record_id=plan.plan_id,
            metadata={"mode": plan.mode.value, "project_type": project_type},
        )

        created_req_ids: list[str] = []
        for idx, req_text in enumerate(requirements or [], start=1):
            req_rec = self.memory.create_record(
                project_id=project_id,
                category=MemoryCategory.REQUIREMENTS,
                title=f"Requirement {idx}",
                content=req_text,
                evidence_type=EvidenceClassification.DOCUMENTATION,
                approval_state=ApprovalState.PROPOSED,
                topic_key=f"req:{idx}",
                author=author,
            )
            self.memory.add_edge(plan_record.record_id, req_rec.record_id, RelationType.IMPLEMENTS)
            created_req_ids.append(req_rec.record_id)

        for finding in plan.audit_findings:
            audit_rec = self.memory.create_record(
                project_id=project_id,
                category=MemoryCategory.EVIDENCE_SOURCES,
                title=finding.title,
                content=finding.description,
                evidence_type=finding.evidence_type,
                approval_state=ApprovalState.CAPTURED,
                source_refs=finding.evidence_refs,
                author="AG-073",
            )
            self.memory.add_edge(plan_record.record_id, audit_rec.record_id, RelationType.DERIVED_FROM)

        with self._lock:
            self._plans[plan.plan_id] = plan
            self._plan_memory_ids[plan.plan_id] = plan_record.record_id

        self._sync_core_mcp_project(project_id, plan)
        self._emit(
            "planning.executed",
            {
                "project_id": project_id,
                "plan_id": plan.plan_id,
                "mode": plan.mode.value,
                "section_count": plan.section_count,
                "read_only_enforced": plan.read_only_enforced,
            },
        )

        return {
            "plan": plan.to_dict(),
            "memory_record": plan_record.to_dict(),
            "requirement_record_ids": created_req_ids,
            "routing": routing_decision.to_dict(),
            "boundary_enforced": True,
        }

    def run_independent_review(
        self,
        *,
        project_id: str,
        artifact_id: str,
        fresh_context_available: bool = True,
        reviewer_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """Run an isolated Elephant-Goldfish independent review on an artifact or plan."""
        with self._lock:
            plan = self._plans.get(artifact_id)

        if plan is not None:
            draft_content = plan.to_dict()
            target_version = plan.version
        else:
            rec = self.memory.get_record(artifact_id)
            if rec is None:
                raise KeyError(f"Unknown artifact_id '{artifact_id}' in planning or memory.")
            draft_content = rec.to_dict()
            target_version = rec.version

        authorized_refs = [
            r.to_dict()
            for r in self.memory.search(
                project_id=project_id,
                approval_state=ApprovalState.APPROVED,
                limit=20,
            )
        ]

        report = self.review.run_review(
            project_id=project_id,
            target_artifact_id=artifact_id,
            target_version=target_version,
            draft_content=draft_content,
            authorized_references=authorized_refs,
            reviewer_ids=reviewer_ids,
            fresh_context_available=fresh_context_available,
        )

        for finding in report.findings:
            self.memory.create_record(
                project_id=project_id,
                category=MemoryCategory.AGENT_OUTPUTS,
                title=f"Review Finding ({finding.severity.value}): {finding.category}",
                content=finding.finding,
                evidence_type=EvidenceClassification.AGENT_INTERPRETATION,
                approval_state=ApprovalState.IN_REVIEW,
                source_refs=finding.evidence_refs,
                author=finding.reviewer_agent_id,
                metadata={"review_id": report.review_id, "finding_id": finding.finding_id},
            )

        self._emit(
            "review.completed",
            {
                "project_id": project_id,
                "review_id": report.review_id,
                "artifact_id": artifact_id,
                "independent_review_performed": report.independent_review_performed,
                "findings_count": len(report.findings),
            },
        )
        return report.to_dict()

    def approve_plan(self, *, project_id: str, plan_id: str, approver: str) -> dict[str, Any]:
        """Human approval gate promoting a plan and its memory record to APPROVED."""
        if not approver or not approver.strip():
            raise ValueError("Human approver identity is required.")
        with self._lock:
            plan = self._plans.get(plan_id)
            if plan is None or plan.project_id != project_id:
                raise KeyError(f"Unknown plan_id '{plan_id}' for project '{project_id}'.")
            plan.approval_status = ApprovalState.APPROVED
            plan.approved_by = approver
            mem_id = self._plan_memory_ids.get(plan_id)

        approved_mem = self.memory.approve_record(mem_id, approver=approver) if mem_id else None
        plan.approved_at = approved_mem.approved_at if approved_mem else None
        self._sync_core_mcp_project(project_id, plan)
        self._emit("plan.approved", {"project_id": project_id, "plan_id": plan_id, "approver": approver})
        return {
            "plan": plan.to_dict(),
            "memory_record": approved_mem.to_dict() if approved_mem else None,
        }

    def generate_handoff(
        self,
        *,
        project_id: str,
        plan_id: str,
        target_ide: str = "generic",
    ) -> dict[str, Any]:
        """Generate a structured AI IDE handoff package with truthful approval status."""
        with self._lock:
            plan = self._plans.get(plan_id)
            if plan is None or plan.project_id != project_id:
                raise KeyError(f"Unknown plan_id '{plan_id}' for project '{project_id}'.")
        artifacts = self.memory.list_artifacts(project_id=project_id)
        package = self.handoff_packager.build_package(
            plan,
            target_ide=target_ide,
            source_artifacts=[
                {
                    "artifact_id": a["record_id"],
                    "version": a["version"],
                    "approval_state": a["approval_state"],
                }
                for a in artifacts
                if a["record_id"] == plan_id
            ],
        )
        self._emit(
            "handoff.generated",
            {
                "project_id": project_id,
                "plan_id": plan_id,
                "handoff_id": package.handoff_id,
                "is_approved_baseline": package.is_approved_baseline,
            },
        )
        return package.to_dict()

    def get_memory_snapshot(self, project_id: str | None = None, query: str = "") -> dict[str, Any]:
        """Return memory summary, search results, and conflict report."""
        records = self.memory.search(query=query, project_id=project_id, limit=100)
        return {
            "summary": self.memory.get_summary(project_id=project_id),
            "records": [r.to_dict() for r in records],
            "conflicts": [c.to_dict() for c in self.memory.detect_conflicts(project_id=project_id)],
        }

    def get_mcp_servers_status(self) -> dict[str, Any]:
        """Return truthful registered MCP servers and statuses."""
        servers = self.mcp_registry.list_servers()
        return {
            "servers": servers,
            "count": len(servers),
        }

    def get_core_mcp_info(self) -> dict[str, Any]:
        """Return OpenIncursionCoreMcpServer tools, resources, and prompts."""
        return {
            "tools": self.core_mcp_server.list_tools(),
            "resources": self.core_mcp_server.list_resources(),
            "prompts": self.core_mcp_server.list_prompts(),
        }

    def get_providers_status(self) -> dict[str, Any]:
        """Return AI provider registry snapshot and usage summary."""
        return {
            "registry": self.provider_registry.snapshot(),
            "usage": self.provider_router.get_usage_summary(),
        }

    def get_overview(self, project_id: str | None = None) -> dict[str, Any]:
        """Return unified platform overview across all subsystems."""
        with self._lock:
            plans = [
                copy.deepcopy(p.to_dict())
                for p in self._plans.values()
                if project_id is None or p.project_id == project_id
            ]
        return {
            "product": "Open Incursion",
            "planning_only_boundary": True,
            "plans_count": len(plans),
            "plans": plans,
            "memory": self.memory.get_summary(project_id=project_id),
            "reviews": self.review.list_reviews(project_id=project_id),
            "mcp_servers": self.get_mcp_servers_status(),
            "providers": self.provider_registry.snapshot(),
            "urls": self.url_config.to_dict() if hasattr(self.url_config, "to_dict") else {},
            "security": self.security_overview(),
            "debugger": self.debugger_overview(),
        }

    def security_overview(self) -> dict[str, Any]:
        return self.security_review.get_overview()

    def security_controls(self) -> dict[str, Any]:
        return self.security_review.evaluate_all_controls()

    def security_rbac(self) -> dict[str, Any]:
        return {
            "matrix": self.rbac_debugger.get_matrix(),
            "scenarios": self.rbac_debugger.run_all_scenarios(),
        }

    def debugger_overview(self) -> dict[str, Any]:
        return self.debugger.get_overview()

    def debugger_sessions(self, limit: int = 20) -> dict[str, Any]:
        return {"sessions": self.debugger.list_sessions(limit=limit)}

    def diagnose(
        self,
        *,
        target: Any = None,
        problem_description: str = "",
        domains: list[str] | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self.debugger.diagnose(
            target=target,
            problem_description=problem_description,
            domains=domains,
            context=context,
        )

    def ai_security_review(
        self,
        *,
        target: str | None = None,
        provider: str | None = None,
        ai_findings: dict[str, Any] | str | None = None,
    ) -> dict[str, Any]:
        routing = self.provider_router.route(
            RoutingRequest(
                task_category="security_review",
                required_capabilities=("reasoning",),
                preferred_provider=provider,
            )
        )
        findings_payload: dict[str, Any] | str = ai_findings or {
            "target": target or str(self.workspace_root),
            "claims": [],
        }
        validation = self.security_review.validate_ai_review(
            findings_payload,
            workspace_root=self.workspace_root,
        )
        return {
            "provider_routing": routing.to_dict() if hasattr(routing, "to_dict") else str(routing),
            "validation": validation,
            "ai_certifies_security": False,
        }


MasterEngine = MasterOrchestrator
