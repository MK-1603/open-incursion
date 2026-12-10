"""Root Cause Analysis and Controlled Patch Proposal Engine.

Correlates diagnostic evidence across specialized debuggers, identifies primary
root causes, explains downstream impact, recommends fixes, and enforces
approval gates for destructive or production changes.
"""
from __future__ import annotations

import difflib
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union


@dataclass
class EvidenceItem:
    """Structured diagnostic evidence collected by a debugger."""

    source: str
    category: str
    summary: str
    details: Dict[str, Any] = field(default_factory=dict)
    severity: str = "medium"
    location: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PatchProposal:
    """Controlled patch proposal with mandatory approval for risky changes."""

    proposal_id: str
    target_file: str
    description: str
    diff_preview: str
    risk_level: str = "low"
    environment: str = "development"
    destructive: bool = False
    requires_approval: bool = False
    approved: bool = False
    approved_by: Optional[str] = None

    def __post_init__(self) -> None:
        if (
            self.destructive
            or self.environment.lower() == "production"
            or self.risk_level.lower() in {"high", "critical"}
        ):
            self.requires_approval = True

    def approve(self, approver: str) -> None:
        """Record explicit human/reviewer approval for this proposal."""
        if not approver or not approver.strip():
            raise ValueError("Approver identity must be non-empty.")
        self.approved = True
        self.approved_by = approver.strip()

    def can_apply(self) -> bool:
        """Return True only when all approval requirements are satisfied."""
        return (not self.requires_approval) or self.approved

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class RootCauseReport:
    """Structured root cause analysis, impact explanation, and remediation plan."""

    incident_id: str
    root_cause: str
    confidence: float
    category: str
    contributing_factors: List[str] = field(default_factory=list)
    impact_explanation: str = ""
    affected_components: List[str] = field(default_factory=list)
    fix_recommendations: List[str] = field(default_factory=list)
    patch_proposals: List[PatchProposal] = field(default_factory=list)
    evidence: List[EvidenceItem] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["patch_proposals"] = [p.to_dict() for p in self.patch_proposals]
        data["evidence"] = [e.to_dict() for e in self.evidence]
        return data


class RootCauseAnalyzer:
    """Correlates multi-domain evidence to determine root cause and safe fixes."""

    _SEVERITY_WEIGHTS: Dict[str, float] = {
        "critical": 1.0,
        "high": 0.85,
        "medium": 0.6,
        "low": 0.35,
        "info": 0.15,
    }

    _CATEGORY_RULES: List[tuple[str, tuple[str, ...], str, str]] = [
        (
            "security",
            ("secret", "sqli", "injection", "eval", "exec", "auth", "rbac", "traversal", "csrf", "ssrf", "shell=true"),
            "Insecure code pattern, missing authorization, or exposed sensitive data.",
            "Increases risk of unauthorized access, data exposure, or remote code execution.",
        ),
        (
            "code",
            ("syntaxerror", "syntax", "ast", "indentation", "mutable default", "bare except", "undefined"),
            "Source code syntax or static structural defect.",
            "Prevents module compilation or causes unpredictable runtime behavior.",
        ),
        (
            "database",
            ("sql", "sqlite", "database", "lock", "deadlock", "drop table", "missing where", "schema", "query"),
            "Unsafe, malformed, or unoptimized database query or schema state.",
            "Risks data corruption, query failures, or degraded persistence throughput.",
        ),
        (
            "api",
            ("http", "500", "502", "503", "404", "401", "403", "status", "endpoint", "cors", "payload"),
            "API contract mismatch, invalid request/response handling, or endpoint error.",
            "Breaks client-server communication and downstream API consumers.",
        ),
        (
            "runtime",
            ("traceback", "exception", "typeerror", "valueerror", "keyerror", "attributeerror", "zerodivision"),
            "Unhandled runtime exception during execution.",
            "Causes request/task aborts and service instability.",
        ),
        (
            "mcp",
            ("mcp", "jsonrpc", "json-rpc", "tool_schema", "stdio", "transport"),
            "MCP protocol envelope or tool registration mismatch.",
            "Prevents reliable tool discovery and invocation across MCP clients.",
        ),
        (
            "agent",
            ("agent", "loop", "max_steps", "tool_call", "handoff", "hallucination", "boundary"),
            "Agent orchestration loop, boundary violation, or tool-call failure.",
            "Degrades autonomous task completion and may exhaust execution budgets.",
        ),
        (
            "workflow",
            ("workflow", "cycle", "dag", "dependency", "unreachable", "rollback", "step_failed"),
            "Workflow DAG ordering, dependency, or failure-recovery defect.",
            "Blocks multi-step pipeline execution or leaves partial state behind.",
        ),
        (
            "integration",
            ("webhook", "timeout", "retry", "circuit", "integration", "external", "backoff"),
            "External integration configuration or resilience gap.",
            "Causes cascading failures when third-party services degrade.",
        ),
        (
            "performance",
            ("latency", "memory", "slow", "n+1", "bottleneck", "timeout_ms", "tracemalloc"),
            "Resource contention, high latency, or memory inefficiency.",
            "Degrades user-facing responsiveness and increases infrastructure cost.",
        ),
        (
            "dependency",
            ("import", "module", "package", "version", "unpinned", "requirements", "pyproject"),
            "Missing, incompatible, or unpinned software dependency.",
            "Causes environment drift and non-reproducible builds or import failures.",
        ),
        (
            "ui",
            ("html", "dom", "aria", "alt", "accessibility", "label", "route", "template"),
            "UI markup, accessibility, or client routing defect.",
            "Degrades user experience and violates accessibility compliance.",
        ),
    ]

    def _normalize_evidence(
        self, evidence: Sequence[Union[EvidenceItem, Dict[str, Any]]]
    ) -> List[EvidenceItem]:
        normalized: List[EvidenceItem] = []
        for item in evidence:
            if isinstance(item, EvidenceItem):
                normalized.append(item)
            elif isinstance(item, dict):
                normalized.append(
                    EvidenceItem(
                        source=str(item.get("source", "unknown")),
                        category=str(item.get("category", "general")),
                        summary=str(item.get("summary", "")),
                        details=dict(item.get("details", {})),
                        severity=str(item.get("severity", "medium")).lower(),
                        location=item.get("location"),
                    )
                )
        return normalized

    def analyze(
        self,
        problem_description: str,
        evidence: Sequence[Union[EvidenceItem, Dict[str, Any]]],
        context: Optional[Dict[str, Any]] = None,
    ) -> RootCauseReport:
        """Correlate evidence items and produce a RootCauseReport."""
        ctx = context or {}
        items = self._normalize_evidence(evidence)
        incident_id = str(ctx.get("incident_id") or f"inc-{uuid.uuid4().hex[:8]}")

        if not items and not problem_description.strip():
            return RootCauseReport(
                incident_id=incident_id,
                root_cause="Insufficient diagnostic evidence to determine root cause.",
                confidence=0.1,
                category="unknown",
                impact_explanation="No failing signals or problem description provided.",
                fix_recommendations=["Collect logs, stack traces, or target artifacts and re-run diagnosis."],
            )

        corpus_parts = [problem_description.lower()]
        for item in items:
            corpus_parts.append(f"{item.category} {item.summary} {item.details}".lower())
        corpus = " ".join(corpus_parts)

        best_category = "general"
        best_cause = problem_description.strip() or "Unclassified operational issue."
        best_impact = "May cause degraded reliability or unexpected behavior in affected components."
        best_score = 0.0

        for cat, keywords, default_cause, default_impact in self._CATEGORY_RULES:
            hits = sum(1 for kw in keywords if kw in corpus)
            cat_items = [e for e in items if e.category.lower() == cat]
            weight = sum(self._SEVERITY_WEIGHTS.get(e.severity, 0.5) for e in cat_items)
            score = hits * 0.35 + weight
            if score > best_score:
                best_score = score
                best_category = cat
                best_cause = default_cause
                best_impact = default_impact

        sorted_items = sorted(
            items,
            key=lambda e: self._SEVERITY_WEIGHTS.get(e.severity, 0.5),
            reverse=True,
        )
        if sorted_items:
            top = sorted_items[0]
            if top.summary:
                best_cause = f"{best_cause} Primary signal: {top.summary}"

        affected = sorted({e.source for e in items if e.source})
        contributing = [
            f"[{e.severity.upper()}] {e.source}: {e.summary}"
            for e in sorted_items[1:6]
            if e.summary
        ]

        confidence = min(0.98, round(0.35 + 0.15 * len(items) + min(0.35, best_score * 0.15), 2))
        if not items:
            confidence = 0.35

        recommendations = list(ctx.get("recommendations", []))
        if not recommendations:
            recommendations = self._default_recommendations(best_category, sorted_items)

        proposals: List[PatchProposal] = []
        for raw_prop in ctx.get("patch_proposals", []):
            if isinstance(raw_prop, PatchProposal):
                proposals.append(raw_prop)
            elif isinstance(raw_prop, dict):
                proposals.append(
                    self.propose_patch(
                        target_file=str(raw_prop.get("target_file", "unknown")),
                        original=str(raw_prop.get("original", "")),
                        updated=str(raw_prop.get("updated", "")),
                        description=str(raw_prop.get("description", "Proposed fix")),
                        destructive=bool(raw_prop.get("destructive", False)),
                        environment=str(raw_prop.get("environment", ctx.get("environment", "development"))),
                        risk_level=str(raw_prop.get("risk_level", "low")),
                    )
                )

        return RootCauseReport(
            incident_id=incident_id,
            root_cause=best_cause,
            confidence=confidence,
            category=best_category,
            contributing_factors=contributing,
            impact_explanation=best_impact,
            affected_components=affected,
            fix_recommendations=recommendations,
            patch_proposals=proposals,
            evidence=items,
        )

    def _default_recommendations(self, category: str, items: List[EvidenceItem]) -> List[str]:
        defaults = {
            "security": [
                "Remove hardcoded secrets and load credentials from environment/secret manager.",
                "Enforce deny-by-default authorization and input validation at boundaries.",
            ],
            "code": [
                "Fix reported syntax or static AST issues and run unit tests.",
            ],
            "database": [
                "Use parameterized queries and ensure WHERE clauses on mutating statements.",
            ],
            "api": [
                "Validate request/response schemas, status codes, and required auth/CORS headers.",
            ],
            "runtime": [
                "Add explicit error handling and guard against None/missing keys at the failing call site.",
            ],
            "mcp": [
                "Ensure JSON-RPC 2.0 envelope compliance and valid tool schema definitions.",
            ],
            "agent": [
                "Enforce max-step bounds, tool-call validation, and explicit fallback paths.",
            ],
            "workflow": [
                "Resolve cyclic or missing step dependencies and add failure compensation.",
            ],
            "integration": [
                "Configure explicit timeouts, bounded retries with backoff, and payload verification.",
            ],
            "performance": [
                "Profile hot paths, eliminate N+1 operations, and bound in-memory buffers.",
            ],
            "dependency": [
                "Pin dependency versions and verify required packages are installed in the active environment.",
            ],
            "ui": [
                "Fix malformed markup and add missing accessibility attributes (alt, aria-label, title).",
            ],
        }
        recs = list(defaults.get(category, ["Inspect collected evidence and apply targeted remediation."]))
        for item in items[:2]:
            rec = item.details.get("recommendation")
            if isinstance(rec, str) and rec and rec not in recs:
                recs.append(rec)
        return recs

    def propose_patch(
        self,
        target_file: str,
        original: str,
        updated: str,
        description: str,
        destructive: bool = False,
        environment: str = "development",
        risk_level: str = "low",
    ) -> PatchProposal:
        """Create a controlled PatchProposal with unified diff and approval gate."""
        diff = "".join(
            difflib.unified_diff(
                original.splitlines(keepends=True),
                updated.splitlines(keepends=True),
                fromfile=f"a/{target_file}",
                tofile=f"b/{target_file}",
            )
        )
        return PatchProposal(
            proposal_id=f"patch-{uuid.uuid4().hex[:8]}",
            target_file=target_file,
            description=description,
            diff_preview=diff,
            risk_level=risk_level,
            environment=environment,
            destructive=destructive,
        )

    def apply_patch(
        self,
        proposal: PatchProposal,
        updated_content: Optional[str] = None,
        workspace_root: Optional[Path] = None,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Apply a PatchProposal only if approval gates pass and dry_run is False."""
        if not proposal.can_apply():
            return {
                "applied": False,
                "status": "BLOCKED_APPROVAL_REQUIRED",
                "proposal_id": proposal.proposal_id,
                "reason": "Destructive, high-risk, or production patch requires explicit approval.",
            }

        if dry_run:
            return {
                "applied": False,
                "status": "DRY_RUN_VALIDATED",
                "proposal_id": proposal.proposal_id,
                "target_file": proposal.target_file,
                "diff_preview": proposal.diff_preview,
            }

        if workspace_root is None or updated_content is None:
            return {
                "applied": False,
                "status": "MISSING_TARGET_OR_CONTENT",
                "proposal_id": proposal.proposal_id,
            }

        root = workspace_root.resolve()
        target = (root / proposal.target_file).resolve()
        if not str(target).startswith(str(root)):
            return {
                "applied": False,
                "status": "BLOCKED_PATH_TRAVERSAL",
                "proposal_id": proposal.proposal_id,
            }

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(updated_content, encoding="utf-8")
        return {
            "applied": True,
            "status": "APPLIED",
            "proposal_id": proposal.proposal_id,
            "target_file": str(target),
        }
