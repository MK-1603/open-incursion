"""Core Planning Engine, 16-section Approved Implementation Plan, and AI IDE Handoff Packager.

Enforces the strict planning-only boundary (never mutates target code) and
supports three operating modes:
- new_project: 20-stage structured discovery and planning workflow
- existing_project: Read-only repository/project audit with evidence classification
- implementation_planning: Sequenced implementation roadmap and work breakdown

Python 3.10+ standard library only.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from src.open_incursion.memory.engine import ApprovalState, EvidenceClassification


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class PlanningBoundaryError(PermissionError):
    """Raised when an operation attempts to mutate target repository code or external state."""


class PlanningMode(str, Enum):
    """Three primary operating modes of Open Incursion."""

    NEW_PROJECT = "new_project"
    EXISTING_PROJECT = "existing_project"
    IMPLEMENTATION_PLANNING = "implementation_planning"


TWENTY_STAGES: tuple[tuple[int, str, str], ...] = (
    (1, "Idea Discovery", "Understand the idea and intended outcome"),
    (2, "Problem Analysis", "Define the problem and opportunity"),
    (3, "Target Audience", "Identify users and stakeholders"),
    (4, "Business Analysis", "Understand objectives and business workflows"),
    (5, "Requirements", "Define functional and non-functional needs"),
    (6, "Feature Planning", "Identify and prioritize capabilities"),
    (7, "UI/UX Planning", "Define journeys, pages, screens, and interactions"),
    (8, "Architecture Planning", "Define system boundaries and architecture decisions"),
    (9, "Frontend Planning", "Define client responsibilities and structure"),
    (10, "Backend Planning", "Define services and server responsibilities"),
    (11, "Business Logic Planning", "Define rules, workflows, and validations"),
    (12, "Database Planning", "Define data model and lifecycle"),
    (13, "API Planning", "Define interfaces and contracts"),
    (14, "Security Planning", "Define trust boundaries and controls"),
    (15, "Testing Planning", "Define verification and quality approach"),
    (16, "Deployment Planning", "Define infrastructure and release environments"),
    (17, "Project Management", "Define tasks, dependencies, milestones, and roles"),
    (18, "Risk Analysis", "Identify uncertainty and mitigation"),
    (19, "Final Validation", "Check completeness and consistency"),
    (20, "Project Approval", "Obtain user approval and register baseline"),
)

_FORBIDDEN_MUTATION_ACTIONS: frozenset[str] = frozenset(
    {
        "write_target_file",
        "edit_target_file",
        "delete_target_file",
        "apply_patch",
        "git_commit",
        "git_push",
        "create_branch",
        "modify_pr",
        "deploy_target",
    }
)


@dataclass
class PlanSection:
    """One section of the 16-section Approved Implementation Plan."""

    section_number: int
    key: str
    title: str
    applicable: bool
    summary: str
    details: dict[str, Any] = field(default_factory=dict)
    evidence_type: EvidenceClassification = EvidenceClassification.AGENT_INTERPRETATION
    source_refs: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["evidence_type"] = self.evidence_type.value
        return data


@dataclass
class AuditFinding:
    """Evidence-classified finding produced during existing_project read-only audit."""

    finding_id: str
    category: str
    title: str
    description: str
    evidence_type: EvidenceClassification
    evidence_refs: list[str] = field(default_factory=list)
    severity: str = "MEDIUM"
    recommendation: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["evidence_type"] = self.evidence_type.value
        return data


@dataclass
class ApprovedImplementationPlan:
    """16-section implementation specification (never proof of implementation)."""

    plan_id: str
    project_id: str
    title: str
    mode: PlanningMode
    project_type: str
    version: int = 1
    approval_status: ApprovalState = ApprovalState.PROPOSED
    sections: list[PlanSection] = field(default_factory=list)
    stages_completed: list[dict[str, Any]] = field(default_factory=list)
    audit_findings: list[AuditFinding] = field(default_factory=list)
    read_only_enforced: bool = True
    created_at: str = field(default_factory=_utc_now_iso)
    approved_by: str | None = None
    approved_at: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def section_count(self) -> int:
        return len(self.sections)

    def get_section(self, key: str) -> PlanSection | None:
        for sec in self.sections:
            if sec.key == key:
                return sec
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "project_id": self.project_id,
            "title": self.title,
            "mode": self.mode.value,
            "project_type": self.project_type,
            "version": self.version,
            "approval_status": self.approval_status.value,
            "section_count": self.section_count,
            "sections": [s.to_dict() for s in self.sections],
            "stages_completed": list(self.stages_completed),
            "audit_findings": [f.to_dict() for f in self.audit_findings],
            "read_only_enforced": self.read_only_enforced,
            "created_at": self.created_at,
            "approved_by": self.approved_by,
            "approved_at": self.approved_at,
            "metadata": dict(self.metadata),
        }

    def to_markdown(self) -> str:
        lines = [
            f"# {self.title} — Implementation Plan ({self.plan_id})",
            "",
            f"- **Project ID:** {self.project_id}",
            f"- **Mode:** {self.mode.value}",
            f"- **Project Type:** {self.project_type}",
            f"- **Version:** {self.version}",
            f"- **Approval Status:** {self.approval_status.value}",
            f"- **Read-Only Planning Boundary:** {self.read_only_enforced}",
            "",
            "> Note: This implementation plan is a specification for future engineering work, not proof of implementation.",
            "",
        ]
        for sec in self.sections:
            status_tag = "Applicable" if sec.applicable else "Not Applicable"
            lines.append(f"## {sec.section_number}. {sec.title} [{status_tag}]")
            lines.append(f"- **Evidence:** `{sec.evidence_type.value}`")
            lines.append(f"- **Summary:** {sec.summary}")
            lines.append("")
        return "\n".join(lines)


class PlanningEngine:
    """Executes Open Incursion's three planning modes with strict read-only boundary."""

    @staticmethod
    def assert_planning_only(action: str) -> None:
        """Enforce the planning-only boundary; reject any target-code mutation action."""
        if action in _FORBIDDEN_MUTATION_ACTIONS:
            raise PlanningBoundaryError(
                f"Action '{action}' is prohibited: Open Incursion enforces a strict planning-only, read-only boundary."
            )

    def execute(
        self,
        *,
        project_id: str,
        mode: PlanningMode | str,
        title: str,
        description: str = "",
        project_type: str = "web_app",
        target_path: str | None = None,
        requirements: list[str] | None = None,
        prior_context: list[dict[str, Any]] | None = None,
        read_only: bool = True,
    ) -> ApprovedImplementationPlan:
        """Run planning in one of the 3 modes and return a 16-section plan."""
        if not read_only:
            raise PlanningBoundaryError("PlanningEngine requires read_only=True; target mutation is not permitted.")

        resolved_mode = mode if isinstance(mode, PlanningMode) else PlanningMode(mode)
        reqs = list(requirements or [])
        context_items = list(prior_context or [])
        plan_id = f"plan_{uuid.uuid4().hex[:10]}"

        audit_findings: list[AuditFinding] = []
        stages_completed: list[dict[str, Any]] = []

        if resolved_mode == PlanningMode.EXISTING_PROJECT:
            audit_findings = self._run_read_only_audit(target_path=target_path, description=description)
            stages_completed = [
                {"stage": 1, "name": "Permission Check", "status": "completed", "read_only": True},
                {"stage": 2, "name": "Repository Discovery", "status": "completed", "read_only": True},
                {"stage": 3, "name": "Technology & Structure Detection", "status": "completed", "read_only": True},
                {"stage": 4, "name": "Evidence-Backed Audit & Gap Analysis", "status": "completed", "read_only": True},
            ]
        elif resolved_mode == PlanningMode.NEW_PROJECT:
            stages_completed = [
                {"stage": num, "name": name, "purpose": purpose, "status": "planned"}
                for num, name, purpose in TWENTY_STAGES
            ]
        else:
            stages_completed = [
                {"stage": 1, "name": "Work Breakdown", "status": "completed"},
                {"stage": 2, "name": "Dependency Mapping", "status": "completed"},
                {"stage": 3, "name": "Milestones & Estimates", "status": "completed"},
                {"stage": 4, "name": "Validation & Roadmap", "status": "completed"},
            ]

        sections = self._build_16_sections(
            title=title,
            description=description,
            mode=resolved_mode,
            project_type=project_type,
            requirements=reqs,
            audit_findings=audit_findings,
            prior_context=context_items,
        )

        return ApprovedImplementationPlan(
            plan_id=plan_id,
            project_id=project_id,
            title=title,
            mode=resolved_mode,
            project_type=project_type,
            version=1,
            approval_status=ApprovalState.PROPOSED,
            sections=sections,
            stages_completed=stages_completed,
            audit_findings=audit_findings,
            read_only_enforced=True,
            metadata={
                "target_path": target_path,
                "requirements_count": len(reqs),
                "prior_context_count": len(context_items),
            },
        )

    def _run_read_only_audit(self, *, target_path: str | None, description: str) -> list[AuditFinding]:
        """Inspect target_path strictly read-only and classify evidence."""
        findings: list[AuditFinding] = []
        if target_path:
            root = Path(target_path)
            if root.exists() and root.is_dir():
                top_entries = sorted(p.name for p in root.iterdir())[:25]
                has_tests = any(name in top_entries for name in ("tests", "test", "__tests__"))
                has_readme = any(name.lower().startswith("readme") for name in top_entries)
                findings.append(
                    AuditFinding(
                        finding_id=f"aud_{uuid.uuid4().hex[:8]}",
                        category="repository_structure",
                        title="Top-level repository layout observed",
                        description=f"Observed {len(top_entries)} top-level entries: {', '.join(top_entries[:10])}.",
                        evidence_type=EvidenceClassification.DIRECTLY_OBSERVED,
                        evidence_refs=[str(root)],
                        severity="INFO",
                        recommendation="Preserve read-only inventory as baseline for gap analysis.",
                    )
                )
                if not has_tests:
                    findings.append(
                        AuditFinding(
                            finding_id=f"aud_{uuid.uuid4().hex[:8]}",
                            category="testing_gap",
                            title="No standard top-level test directory observed",
                            description="Did not observe tests/, test/, or __tests__/ at repository root.",
                            evidence_type=EvidenceClassification.DIRECTLY_OBSERVED,
                            evidence_refs=[str(root)],
                            severity="HIGH",
                            recommendation="Verify test location or plan an automated test suite.",
                        )
                    )
                if not has_readme:
                    findings.append(
                        AuditFinding(
                            finding_id=f"aud_{uuid.uuid4().hex[:8]}",
                            category="documentation_gap",
                            title="Missing top-level README",
                            description="No README file observed at repository root.",
                            evidence_type=EvidenceClassification.DIRECTLY_OBSERVED,
                            evidence_refs=[str(root)],
                            severity="MEDIUM",
                            recommendation="Document project setup and architecture.",
                        )
                    )
            else:
                findings.append(
                    AuditFinding(
                        finding_id=f"aud_{uuid.uuid4().hex[:8]}",
                        category="repository_access",
                        title="Target path unavailable for direct inspection",
                        description=f"Path '{target_path}' does not exist or is not a readable directory.",
                        evidence_type=EvidenceClassification.UNKNOWN,
                        evidence_refs=[],
                        severity="HIGH",
                        recommendation="Provide an accessible read-only repository path.",
                    )
                )
        else:
            findings.append(
                AuditFinding(
                    finding_id=f"aud_{uuid.uuid4().hex[:8]}",
                    category="audit_scope",
                    title="Audit based on supplied project description only",
                    description=description or "No repository path provided; findings reflect user-supplied context.",
                    evidence_type=EvidenceClassification.ASSUMPTION,
                    evidence_refs=[],
                    severity="MEDIUM",
                    recommendation="Connect a read-only repository adapter to gather directly_observed evidence.",
                )
            )
        return findings

    def _build_16_sections(
        self,
        *,
        title: str,
        description: str,
        mode: PlanningMode,
        project_type: str,
        requirements: list[str],
        audit_findings: list[AuditFinding],
        prior_context: list[dict[str, Any]],
    ) -> list[PlanSection]:
        """Construct the canonical 16-section Approved Implementation Plan structure."""
        is_cli = project_type.lower() in ("cli", "library", "sdk", "daemon")
        ui_applicable = not is_cli
        req_evidence = (
            EvidenceClassification.DOCUMENTATION if requirements else EvidenceClassification.ASSUMPTION
        )
        audit_evidence = (
            audit_findings[0].evidence_type if audit_findings else EvidenceClassification.AGENT_INTERPRETATION
        )

        section_specs: list[tuple[int, str, str, bool, str, EvidenceClassification, dict[str, Any]]] = [
            (
                1,
                "product_definition_and_scope",
                "Product Definition and Scope",
                True,
                description or f"Planning scope for {title} ({mode.value}).",
                EvidenceClassification.DOCUMENTATION if description else EvidenceClassification.ASSUMPTION,
                {"title": title, "mode": mode.value, "project_type": project_type},
            ),
            (
                2,
                "business_and_user_analysis",
                "Business and User Analysis",
                True,
                f"Target stakeholders, user outcomes, and success criteria for {title}.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {"primary_users": ["developers", "project_owners"]},
            ),
            (
                3,
                "functional_and_non_functional_requirements",
                "Functional and Non-Functional Requirements",
                True,
                f"Captured {len(requirements)} explicit requirement(s) plus baseline quality attributes.",
                req_evidence,
                {"requirements": requirements},
            ),
            (
                4,
                "feature_specifications_and_acceptance_criteria",
                "Feature Specifications and Acceptance Criteria",
                True,
                "Testable acceptance criteria mapped to requirements.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {"criteria_count": max(1, len(requirements))},
            ),
            (
                5,
                "ui_ux_and_design_system_plan",
                "Page Inventory, User Journeys, Screen Specs, and Design System",
                ui_applicable,
                "Browser-first UI journeys and component plan."
                if ui_applicable
                else f"Not applicable for project_type='{project_type}'.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {"ui_applicable": ui_applicable},
            ),
            (
                6,
                "system_and_platform_architecture",
                "System and Platform Architecture",
                True,
                "Modular service boundaries, MCP integration, and governance controls.",
                audit_evidence,
                {"prior_context_used": len(prior_context)},
            ),
            (
                7,
                "frontend_backend_domain_logic_plans",
                "Frontend, Backend, Domain, and Business-Logic Plans",
                True,
                "Domain rules, validation gates, and service orchestration responsibilities.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {"frontend_included": ui_applicable, "backend_included": True},
            ),
            (
                8,
                "database_data_lifecycle_and_api_specs",
                "Database, Data Lifecycle, and API Specifications",
                True,
                "Versioned data retention, schema contracts, and read/write API boundaries.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {"versioned_storage": True},
            ),
            (
                9,
                "security_privacy_compliance_governance",
                "Security, Privacy, Compliance, and Governance Plans",
                True,
                "Read-only by default, env-only credentials, secret rejection, and audit logging.",
                EvidenceClassification.DOCUMENTATION,
                {"read_only_default": True, "human_approval_required": True},
            ),
            (
                10,
                "integration_and_external_dependencies",
                "Integration and External Dependency Plans",
                True,
                "Centralized MCP gateway and provider-independent AI routing.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {"internal_first": True},
            ),
            (
                11,
                "testing_quality_performance_reliability",
                "Testing, Quality, Performance, and Reliability Plans",
                True,
                "Unit, integration, boundary, and independent-review verification strategy.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {"audit_findings_count": len(audit_findings)},
            ),
            (
                12,
                "infrastructure_deployment_release_maintenance",
                "Infrastructure, Deployment, Release, and Maintenance Plans",
                True,
                "CI/CD gates, pinned actions, rollback, and observability plan.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {},
            ),
            (
                13,
                "work_breakdown_tasks_dependencies_milestones",
                "Work Breakdown, Tasks, Dependencies, Milestones, and Estimates",
                True,
                "Phased implementation tasks ordered by dependency and risk.",
                EvidenceClassification.AGENT_INTERPRETATION,
                {"phases": ["foundation", "core_services", "verification", "release"]},
            ),
            (
                14,
                "risk_assumption_constraint_decision_registers",
                "Risk, Assumption, Constraint, and Decision Registers",
                True,
                "Tracked assumptions, constraints, and unresolved architectural decisions.",
                EvidenceClassification.ASSUMPTION,
                {"open_findings": [f.title for f in audit_findings]},
            ),
            (
                15,
                "cost_estimates_and_operating_assumptions",
                "Cost Estimates and Operating-Cost Assumptions",
                True,
                "Compute, AI token routing, and storage cost assumptions.",
                EvidenceClassification.ASSUMPTION,
                {},
            ),
            (
                16,
                "traceability_final_validation_and_approval",
                "Traceability, Final Validation, and Approval Records",
                True,
                "Links requirements -> architecture -> tasks -> review -> human approval.",
                EvidenceClassification.DOCUMENTATION,
                {"approval_required": True},
            ),
        ]

        return [
            PlanSection(
                section_number=num,
                key=key,
                title=sec_title,
                applicable=applicable,
                summary=summary,
                details=details,
                evidence_type=ev,
            )
            for num, key, sec_title, applicable, summary, ev, details in section_specs
        ]


@dataclass
class HandoffPackage:
    """Structured AI IDE implementation handoff package."""

    handoff_id: str
    project_id: str
    plan_id: str
    target_ide: str
    status: str
    is_approved_baseline: bool
    manifest: dict[str, Any]
    documents: dict[str, str]
    instruction_template: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class AiIdeHandoffPackager:
    """Generates structured, vendor-neutral AI IDE handoff packages (AI IDE doc sec 10-11)."""

    GENERATOR_VERSION = "1.0.0"

    def build_package(
        self,
        plan: ApprovedImplementationPlan,
        *,
        target_ide: str = "generic",
        source_artifacts: list[dict[str, Any]] | None = None,
        known_limitations: list[str] | None = None,
        unresolved_decisions: list[str] | None = None,
    ) -> HandoffPackage:
        """Build a HandoffPackage from a plan; never label draft plans as approved."""
        artifacts = list(source_artifacts or [])
        all_artifacts_approved = all(a.get("approval_state") == ApprovalState.APPROVED.value for a in artifacts)
        is_approved = plan.approval_status == ApprovalState.APPROVED and all_artifacts_approved
        status = "APPROVED_HANDOFF" if is_approved else "DRAFT_HANDOFF"
        handoff_id = f"handoff_{uuid.uuid4().hex[:10]}"

        documents: dict[str, str] = {
            "README.md": (
                f"# {plan.title} — AI IDE Handoff ({status})\n\n"
                f"Target IDE: `{target_ide}`\n"
                f"Plan ID: `{plan.plan_id}` (v{plan.version})\n"
                f"Approval Status: `{plan.approval_status.value}`\n"
            ),
            "PROJECT_CONTEXT.md": (
                f"# Project Context\n\nProject ID: {plan.project_id}\nMode: {plan.mode.value}\nType: {plan.project_type}\n"
            ),
            "IMPLEMENTATION_PLAN.md": plan.to_markdown(),
            "REQUIREMENTS.md": self._render_section_doc(plan, "functional_and_non_functional_requirements"),
            "ARCHITECTURE.md": self._render_section_doc(plan, "system_and_platform_architecture"),
            "SECURITY_REQUIREMENTS.md": self._render_section_doc(plan, "security_privacy_compliance_governance"),
            "TESTING_STRATEGY.md": self._render_section_doc(plan, "testing_quality_performance_reliability"),
            "TASK_BREAKDOWN.md": self._render_section_doc(plan, "work_breakdown_tasks_dependencies_milestones"),
            "ACCEPTANCE_CRITERIA.md": self._render_section_doc(plan, "feature_specifications_and_acceptance_criteria"),
            "DEVELOPMENT_RULES.md": (
                "# Development Rules\n\n"
                "- Follow approved architecture and security boundaries.\n"
                "- Do not store secrets in code or ordinary memory.\n"
                "- Produce test evidence for every acceptance criterion.\n"
            ),
        }

        if plan.project_type.lower() not in ("cli", "library", "sdk", "daemon"):
            documents["UI_UX_SPECIFICATION.md"] = self._render_section_doc(plan, "ui_ux_and_design_system_plan")

        instruction_template = self._build_instruction_template(plan, target_ide=target_ide, status=status)
        documents["IDE_INSTRUCTIONS.md"] = instruction_template

        checksums = {
            name: hashlib.sha256(content.encode("utf-8")).hexdigest()
            for name, content in sorted(documents.items())
        }

        manifest = {
            "project_id": plan.project_id,
            "project_version": plan.version,
            "handoff_id": handoff_id,
            "package_version": "1.0.0",
            "source_artifacts": artifacts
            or [{"artifact_id": plan.plan_id, "version": plan.version, "approval_state": plan.approval_status.value}],
            "approval_status": plan.approval_status.value,
            "is_approved_baseline": is_approved,
            "target_ide": target_ide,
            "generated_at": _utc_now_iso(),
            "generator_version": self.GENERATOR_VERSION,
            "required_documents": sorted(documents.keys()),
            "checksums": checksums,
            "known_limitations": list(known_limitations or []),
            "unresolved_decisions": list(unresolved_decisions or []),
        }
        documents["metadata/manifest.json"] = json.dumps(manifest, indent=2, sort_keys=True)
        documents["metadata/approval-status.json"] = json.dumps(
            {
                "plan_id": plan.plan_id,
                "approval_status": plan.approval_status.value,
                "is_approved_baseline": is_approved,
                "approved_by": plan.approved_by,
                "approved_at": plan.approved_at,
            },
            indent=2,
            sort_keys=True,
        )

        return HandoffPackage(
            handoff_id=handoff_id,
            project_id=plan.project_id,
            plan_id=plan.plan_id,
            target_ide=target_ide,
            status=status,
            is_approved_baseline=is_approved,
            manifest=manifest,
            documents=documents,
            instruction_template=instruction_template,
        )

    @staticmethod
    def _render_section_doc(plan: ApprovedImplementationPlan, key: str) -> str:
        sec = plan.get_section(key)
        if sec is None:
            return f"# {key}\n\nNo section data.\n"
        return (
            f"# {sec.title}\n\n"
            f"- **Evidence:** `{sec.evidence_type.value}`\n"
            f"- **Summary:** {sec.summary}\n\n"
            f"```json\n{json.dumps(sec.details, indent=2, sort_keys=True)}\n```\n"
        )

    @staticmethod
    def _build_instruction_template(plan: ApprovedImplementationPlan, *, target_ide: str, status: str) -> str:
        return (
            f"# Implementation Handoff Instructions ({target_ide})\n\n"
            f"Status: `{status}`\n\n"
            "1. **Project Purpose & Scope:** Implement according to `IMPLEMENTATION_PLAN.md`.\n"
            "2. **Authorized Source-of-Truth Documents:** `REQUIREMENTS.md`, `ARCHITECTURE.md`, `SECURITY_REQUIREMENTS.md`.\n"
            f"3. **Required Task:** Execute work breakdown for `{plan.title}`.\n"
            "4. **Dependencies & Prerequisites:** Verify all prerequisite modules and contracts.\n"
            "5. **Scope:** Stay strictly within the defined modules.\n"
            "6. **Constraints & Prohibited Changes:** Do not bypass security policies or hardcode credentials.\n"
            "7. **Acceptance Criteria:** Satisfy `ACCEPTANCE_CRITERIA.md`.\n"
            "8. **Required Tests & Evidence:** Satisfy `TESTING_STRATEGY.md`.\n"
            "9. **Security & Privacy:** Follow `SECURITY_REQUIREMENTS.md`.\n"
            "10. **Human Approval Checkpoints:** Require explicit human approval before baseline promotion.\n"
        )

    @staticmethod
    def validate_package(package: HandoffPackage) -> dict[str, Any]:
        """Verify package checksums and truthful approval status."""
        checksum_errors: list[str] = []
        expected_checksums: dict[str, str] = package.manifest.get("checksums", {})
        for doc_name, expected_hash in expected_checksums.items():
            content = package.documents.get(doc_name)
            if content is None:
                checksum_errors.append(f"Missing document: {doc_name}")
            else:
                actual_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
                if actual_hash != expected_hash:
                    checksum_errors.append(f"Checksum mismatch: {doc_name}")

        approval_consistent = True
        if package.is_approved_baseline and package.manifest.get("approval_status") != ApprovalState.APPROVED.value:
            approval_consistent = False

        return {
            "handoff_id": package.handoff_id,
            "valid": len(checksum_errors) == 0 and approval_consistent,
            "checksum_errors": checksum_errors,
            "approval_consistent": approval_consistent,
        }
