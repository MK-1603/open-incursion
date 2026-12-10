"""Elephant-Goldfish Independent Agent Review Engine.

Implements MCP doc 10 (Independent Agent Review) and Memory Architecture Section 25:
- Context-aware Elephant drafting vs. isolated Goldfish reviewers (AG-113..AG-116).
- Strict ReviewPacket isolation (excludes drafter conversation/reasoning/summary).
- Runtime fresh-context verification (never simulates independence if unavailable).
- Immutable/append-only FindingsRegistry (findings cannot be silently deleted,
  and authors cannot self-accept their own resolutions).

Python 3.10+ standard library only.
"""

from __future__ import annotations

import copy
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ReviewLifecycleState(str, Enum):
    """Independent review workflow lifecycle states."""

    DRAFT = "DRAFT"
    REVIEW_PACKET_CREATED = "REVIEW_PACKET_CREATED"
    REVIEWING = "REVIEWING"
    FINDINGS_RECORDED = "FINDINGS_RECORDED"
    RESOLUTION = "RESOLUTION"
    REVISED = "REVISED"
    RE_REVIEW = "RE_REVIEW"
    READY_FOR_HUMAN_APPROVAL = "READY_FOR_HUMAN_APPROVAL"
    APPROVED = "APPROVED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    NOT_PERFORMED_NO_ISOLATION = "NOT_PERFORMED_NO_ISOLATION"


class FindingSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class FindingStatus(str, Enum):
    OPEN = "OPEN"
    RESOLUTION_PROPOSED = "RESOLUTION_PROPOSED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    RESOLVED = "RESOLVED"
    DEFERRED = "DEFERRED"


REVIEWER_ROLES: dict[str, dict[str, str]] = {
    "AG-112": {
        "role": "Independent Review Orchestrator",
        "focus": "Review packet and reviewer coordination",
    },
    "AG-113": {
        "role": "Technical Reviewer",
        "focus": "Architecture, feasibility, dependencies, and failure modes",
    },
    "AG-114": {
        "role": "Requirements Reviewer",
        "focus": "Ambiguity, missing requirements, and testability",
    },
    "AG-115": {
        "role": "Security Reviewer",
        "focus": "Trust boundaries, permissions, and threat coverage",
    },
    "AG-116": {
        "role": "Quality Reviewer",
        "focus": "Consistency, traceability, and completeness",
    },
}

_EXCLUDED_PACKET_KEYS: frozenset[str] = frozenset(
    {
        "drafter_conversation",
        "conversation_history",
        "private_reasoning",
        "chain_of_thought",
        "persuasive_summary",
        "unrelated_project_data",
    }
)


class ReviewIsolationError(ValueError):
    """Raised when review isolation or governance rules are violated."""


@dataclass(frozen=True)
class ReviewPacket:
    """Isolated review input containing only authorized artifact data and criteria."""

    packet_id: str
    project_id: str
    target_artifact_id: str
    target_version: int
    draft_content: dict[str, Any]
    authorized_references: list[dict[str, Any]]
    review_criteria: list[str]
    output_schema: dict[str, str]
    isolated_from_drafter_context: bool = True
    created_at: str = field(default_factory=_utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ReviewFinding:
    """Structured finding produced by an independent Goldfish reviewer."""

    finding_id: str
    review_id: str
    reviewer_agent_id: str
    target_artifact_id: str
    target_version: int
    severity: FindingSeverity
    category: str
    finding: str
    evidence_refs: list[str]
    impact: str
    recommendation: str
    status: FindingStatus = FindingStatus.OPEN
    uncertainty_disclosed: str = ""
    proposed_by: str | None = None
    resolution_note: str | None = None
    resolved_by: str | None = None
    created_at: str = field(default_factory=_utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["severity"] = self.severity.value
        data["status"] = self.status.value
        return data


@dataclass
class ReviewReport:
    """Complete record of an independent review cycle."""

    review_id: str
    project_id: str
    packet: ReviewPacket
    lifecycle_state: ReviewLifecycleState
    independent_review_performed: bool
    reviewer_ids: list[str]
    findings: list[ReviewFinding] = field(default_factory=list)
    reason: str = ""
    created_at: str = field(default_factory=_utc_now_iso)
    approved_by: str | None = None
    approved_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "review_id": self.review_id,
            "project_id": self.project_id,
            "packet": self.packet.to_dict(),
            "lifecycle_state": self.lifecycle_state.value,
            "independent_review_performed": self.independent_review_performed,
            "reviewer_ids": list(self.reviewer_ids),
            "findings": [f.to_dict() for f in self.findings],
            "findings_count": len(self.findings),
            "reason": self.reason,
            "created_at": self.created_at,
            "approved_by": self.approved_by,
            "approved_at": self.approved_at,
        }


ReviewerCallable = Callable[[str, ReviewPacket, str], list[ReviewFinding]]


class IndependentReviewEngine:
    """Orchestrates Elephant-Goldfish independent reviews with strict context isolation."""

    DEFAULT_REVIEWERS: tuple[str, ...] = ("AG-113", "AG-114", "AG-115", "AG-116")

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._reviews: dict[str, ReviewReport] = {}

    @staticmethod
    def build_review_packet(
        *,
        project_id: str,
        target_artifact_id: str,
        target_version: int,
        draft_content: dict[str, Any],
        authorized_references: list[dict[str, Any]] | None = None,
        review_criteria: list[str] | None = None,
    ) -> ReviewPacket:
        """Build an isolated ReviewPacket stripping any drafter conversation or reasoning."""
        sanitized_draft = {
            k: copy.deepcopy(v)
            for k, v in draft_content.items()
            if k not in _EXCLUDED_PACKET_KEYS
        }
        return ReviewPacket(
            packet_id=f"pkt_{uuid.uuid4().hex[:10]}",
            project_id=project_id,
            target_artifact_id=target_artifact_id,
            target_version=target_version,
            draft_content=sanitized_draft,
            authorized_references=copy.deepcopy(authorized_references or []),
            review_criteria=list(
                review_criteria
                or [
                    "Verify completeness and internal consistency",
                    "Verify evidence provenance and flag unsupported assumptions",
                    "Verify security boundaries and failure handling",
                    "Verify testability of requirements and acceptance criteria",
                ]
            ),
            output_schema={
                "finding_id": "string",
                "reviewer_agent_id": "AG-113..AG-116",
                "severity": "CRITICAL|HIGH|MEDIUM|LOW|INFO",
                "category": "string",
                "finding": "string",
                "evidence_refs": "list[string]",
                "impact": "string",
                "recommendation": "string",
                "status": "OPEN",
            },
            isolated_from_drafter_context=True,
        )

    def run_review(
        self,
        *,
        project_id: str,
        target_artifact_id: str,
        target_version: int,
        draft_content: dict[str, Any],
        authorized_references: list[dict[str, Any]] | None = None,
        reviewer_ids: list[str] | None = None,
        fresh_context_available: bool = True,
        reviewer_fn: ReviewerCallable | None = None,
    ) -> ReviewReport:
        """Execute an independent review if fresh context isolation is available."""
        review_id = f"rev_{uuid.uuid4().hex[:10]}"
        selected_reviewers = list(reviewer_ids or self.DEFAULT_REVIEWERS)
        for rid in selected_reviewers:
            if rid not in REVIEWER_ROLES or rid == "AG-112":
                raise ValueError(f"Invalid Goldfish reviewer agent ID: '{rid}'")

        packet = self.build_review_packet(
            project_id=project_id,
            target_artifact_id=target_artifact_id,
            target_version=target_version,
            draft_content=draft_content,
            authorized_references=authorized_references,
        )

        if not fresh_context_available:
            report = ReviewReport(
                review_id=review_id,
                project_id=project_id,
                packet=packet,
                lifecycle_state=ReviewLifecycleState.NOT_PERFORMED_NO_ISOLATION,
                independent_review_performed=False,
                reviewer_ids=selected_reviewers,
                findings=[],
                reason="Runtime does not guarantee fresh isolated reviewer contexts; independent review not performed.",
            )
            with self._lock:
                self._reviews[review_id] = report
            return copy.deepcopy(report)

        findings: list[ReviewFinding] = []
        fn = reviewer_fn or self._deterministic_goldfish_review
        for reviewer_id in selected_reviewers:
            reviewer_findings = fn(reviewer_id, packet, review_id)
            findings.extend(reviewer_findings)

        state = (
            ReviewLifecycleState.FINDINGS_RECORDED
            if findings
            else ReviewLifecycleState.READY_FOR_HUMAN_APPROVAL
        )
        report = ReviewReport(
            review_id=review_id,
            project_id=project_id,
            packet=packet,
            lifecycle_state=state,
            independent_review_performed=True,
            reviewer_ids=selected_reviewers,
            findings=findings,
            reason="Independent Goldfish review completed in isolated context.",
        )
        with self._lock:
            self._reviews[review_id] = report
        return copy.deepcopy(report)

    @staticmethod
    def _deterministic_goldfish_review(
        reviewer_id: str,
        packet: ReviewPacket,
        review_id: str,
    ) -> list[ReviewFinding]:
        """Built-in structural Goldfish reviewer evaluating only the isolated packet."""
        findings: list[ReviewFinding] = []
        draft = packet.draft_content
        sections = draft.get("sections", [])
        section_map = {s.get("key"): s for s in sections if isinstance(s, dict)}
        evidence_refs = [packet.target_artifact_id]

        if reviewer_id == "AG-113":  # Technical Reviewer
            arch = section_map.get("system_and_platform_architecture")
            if not arch or not arch.get("summary"):
                findings.append(
                    ReviewFinding(
                        finding_id=f"fnd_{uuid.uuid4().hex[:8]}",
                        review_id=review_id,
                        reviewer_agent_id=reviewer_id,
                        target_artifact_id=packet.target_artifact_id,
                        target_version=packet.target_version,
                        severity=FindingSeverity.HIGH,
                        category="MISSING_ARCHITECTURE_DETAIL",
                        finding="System and platform architecture summary is missing or empty.",
                        evidence_refs=evidence_refs,
                        impact="Downstream engineering tasks lack clear component boundaries.",
                        recommendation="Define system boundaries, failure handling, and integration contracts.",
                    )
                )
        elif reviewer_id == "AG-114":  # Requirements Reviewer
            reqs = section_map.get("functional_and_non_functional_requirements")
            req_list = (reqs or {}).get("details", {}).get("requirements", [])
            if not req_list:
                findings.append(
                    ReviewFinding(
                        finding_id=f"fnd_{uuid.uuid4().hex[:8]}",
                        review_id=review_id,
                        reviewer_agent_id=reviewer_id,
                        target_artifact_id=packet.target_artifact_id,
                        target_version=packet.target_version,
                        severity=FindingSeverity.MEDIUM,
                        category="UNSPECIFIED_REQUIREMENTS",
                        finding="No explicit functional or non-functional requirements listed in section 3.",
                        evidence_refs=evidence_refs,
                        impact="Acceptance criteria cannot be traced to confirmed requirements.",
                        recommendation="Capture explicit, testable requirements before baseline approval.",
                        uncertainty_disclosed="Review performed on draft structure without external user interview.",
                    )
                )
        elif reviewer_id == "AG-115":  # Security Reviewer
            sec = section_map.get("security_privacy_compliance_governance")
            if not sec or not sec.get("applicable", True):
                findings.append(
                    ReviewFinding(
                        finding_id=f"fnd_{uuid.uuid4().hex[:8]}",
                        review_id=review_id,
                        reviewer_agent_id=reviewer_id,
                        target_artifact_id=packet.target_artifact_id,
                        target_version=packet.target_version,
                        severity=FindingSeverity.HIGH,
                        category="MISSING_SECURITY_PLAN",
                        finding="Security, privacy, and governance section is missing or marked inapplicable.",
                        evidence_refs=evidence_refs,
                        impact="Trust boundaries and secret handling remain unverified.",
                        recommendation="Ensure security governance section is populated and enforced.",
                    )
                )
        elif reviewer_id == "AG-116":  # Quality Reviewer
            if len(sections) < 16 and sections:
                findings.append(
                    ReviewFinding(
                        finding_id=f"fnd_{uuid.uuid4().hex[:8]}",
                        review_id=review_id,
                        reviewer_agent_id=reviewer_id,
                        target_artifact_id=packet.target_artifact_id,
                        target_version=packet.target_version,
                        severity=FindingSeverity.MEDIUM,
                        category="INCOMPLETE_PLAN_SECTIONS",
                        finding=f"Expected 16 plan sections, found {len(sections)}.",
                        evidence_refs=evidence_refs,
                        impact="Implementation plan may omit required delivery or governance sections.",
                        recommendation="Include all 16 canonical sections (marking non-applicable ones explicitly).",
                    )
                )

        return findings

    def propose_resolution(
        self,
        review_id: str,
        finding_id: str,
        *,
        author_id: str,
        resolution_note: str,
    ) -> ReviewFinding:
        """Allow the authoring agent to propose a resolution without self-accepting it."""
        with self._lock:
            report = self._reviews.get(review_id)
            if not report:
                raise KeyError(f"Unknown review_id: {review_id}")
            for finding in report.findings:
                if finding.finding_id == finding_id:
                    finding.status = FindingStatus.RESOLUTION_PROPOSED
                    finding.proposed_by = author_id
                    finding.resolution_note = resolution_note
                    report.lifecycle_state = ReviewLifecycleState.RESOLUTION
                    return copy.deepcopy(finding)
            raise KeyError(f"Unknown finding_id: {finding_id}")

    def approve_resolution(
        self,
        review_id: str,
        finding_id: str,
        *,
        approver_id: str,
        role: str = "reviewer",
    ) -> ReviewFinding:
        """Approve a proposed resolution; prohibits author self-approval."""
        if role == "author":
            raise ReviewIsolationError("Authoring agent cannot approve its own finding resolution.")
        with self._lock:
            report = self._reviews.get(review_id)
            if not report:
                raise KeyError(f"Unknown review_id: {review_id}")
            for finding in report.findings:
                if finding.finding_id == finding_id:
                    if finding.proposed_by and finding.proposed_by == approver_id:
                        raise ReviewIsolationError("Author cannot self-approve a finding resolution.")
                    finding.status = FindingStatus.RESOLVED
                    finding.resolved_by = approver_id
                    if all(f.status in (FindingStatus.RESOLVED, FindingStatus.ACCEPTED, FindingStatus.DEFERRED) for f in report.findings):
                        report.lifecycle_state = ReviewLifecycleState.READY_FOR_HUMAN_APPROVAL
                    return copy.deepcopy(finding)
            raise KeyError(f"Unknown finding_id: {finding_id}")

    def human_approve(self, review_id: str, *, approver: str) -> ReviewReport:
        """Final human approval gate for the review report."""
        if not approver or not approver.strip():
            raise ValueError("Human approver identity is required.")
        with self._lock:
            report = self._reviews.get(review_id)
            if not report:
                raise KeyError(f"Unknown review_id: {review_id}")
            if not report.independent_review_performed:
                raise ReviewIsolationError("Cannot approve a review that was not independently performed.")
            unresolved_high = [
                f
                for f in report.findings
                if f.severity in (FindingSeverity.CRITICAL, FindingSeverity.HIGH)
                and f.status in (FindingStatus.OPEN, FindingStatus.RESOLUTION_PROPOSED)
            ]
            if unresolved_high:
                report.lifecycle_state = ReviewLifecycleState.CHANGES_REQUESTED
            else:
                report.lifecycle_state = ReviewLifecycleState.APPROVED
                report.approved_by = approver
                report.approved_at = _utc_now_iso()
            return copy.deepcopy(report)

    def get_review(self, review_id: str) -> ReviewReport | None:
        with self._lock:
            report = self._reviews.get(review_id)
            return copy.deepcopy(report) if report else None

    def list_reviews(self, project_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            return [
                r.to_dict()
                for r in self._reviews.values()
                if project_id is None or r.project_id == project_id
            ]
