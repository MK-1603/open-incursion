"""Persistent, versioned, governance-aware Project Memory Engine.

Implements MCP doc 09 (Memory & Knowledge MCP Architecture) and the
Open Incursion Memory & Knowledge Intelligence specification using
Python 3.10+ standard library only.
"""

from __future__ import annotations

import copy
import re
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class EvidenceClassification(str, Enum):
    """Five-tier evidence provenance classification."""

    DIRECTLY_OBSERVED = "directly_observed"
    DOCUMENTATION = "documentation"
    AGENT_INTERPRETATION = "agent_interpretation"
    ASSUMPTION = "assumption"
    UNKNOWN = "unknown"


class ApprovalState(str, Enum):
    """Memory record governance and approval lifecycle states."""

    CAPTURED = "CAPTURED"
    CLASSIFIED = "CLASSIFIED"
    PROPOSED = "PROPOSED"
    VALIDATING = "VALIDATING"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
    REJECTED = "REJECTED"
    BLOCKED = "BLOCKED"
    SUPERSEDED = "SUPERSEDED"
    ARCHIVED = "ARCHIVED"
    STALE = "STALE"


class MemoryCategory(str, Enum):
    """Canonical 13 project-memory categories."""

    PROJECT_PROFILE = "project_profile"
    DISCOVERY_RESEARCH = "discovery_research"
    REQUIREMENTS = "requirements"
    PRODUCT_UX = "product_ux"
    ARCHITECTURE_DECISIONS = "architecture_decisions"
    DOMAIN_DATA_API = "domain_data_api"
    SECURITY_RISK = "security_risk"
    AGENT_OUTPUTS = "agent_outputs"
    DECISIONS = "decisions"
    TASKS_MILESTONES = "tasks_milestones"
    APPROVALS_GOVERNANCE = "approvals_governance"
    SESSION_HISTORY = "session_history"
    EVIDENCE_SOURCES = "evidence_sources"


class RelationType(str, Enum):
    """Typed knowledge-graph relationship edges."""

    DEPENDS_ON = "depends_on"
    SUPERSEDES = "supersedes"
    CONTRADICTS = "contradicts"
    SUPPORTS = "supports"
    DERIVED_FROM = "derived_from"
    IMPLEMENTS = "implements"
    RELATES_TO = "relates_to"


class SecretRejectedError(ValueError):
    """Raised when a secret or credential is submitted to ordinary memory."""


_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PRIVATE )?KEY-----"),
    re.compile(r"(?i)(?:api[_-]?key|secret[_-]?key|password|access[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9/+_.-]{12,}"),
)


def _contains_secret(text: str) -> bool:
    if not text:
        return False
    return any(pattern.search(text) for pattern in _SECRET_PATTERNS)


@dataclass
class MemoryRecord:
    """Versioned, provenance-tracked memory record."""

    record_id: str
    project_id: str
    category: MemoryCategory
    title: str
    summary: str
    content: str
    version: int = 1
    approval_state: ApprovalState = ApprovalState.PROPOSED
    evidence_type: EvidenceClassification = EvidenceClassification.AGENT_INTERPRETATION
    source_refs: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    topic_key: str = ""
    author: str = "system"
    created_at: str = field(default_factory=_utc_now_iso)
    updated_at: str = field(default_factory=_utc_now_iso)
    approved_by: str | None = None
    approved_at: str | None = None
    rejection_reason: str | None = None
    superseded_by_version: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["category"] = self.category.value
        data["approval_state"] = self.approval_state.value
        data["evidence_type"] = self.evidence_type.value
        return data


@dataclass(frozen=True)
class MemoryEdge:
    """Directed typed relationship between two memory records."""

    source_id: str
    target_id: str
    relation_type: RelationType
    created_at: str = field(default_factory=_utc_now_iso)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "relation_type": self.relation_type.value,
            "created_at": self.created_at,
            "metadata": dict(self.metadata),
        }


@dataclass(frozen=True)
class MemoryConflict:
    """Detected contradiction or governance conflict between memory records."""

    conflict_id: str
    project_id: str
    record_a_id: str
    record_b_id: str
    reason: str
    severity: str
    detected_at: str = field(default_factory=_utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_AUTHORITY_RANK: dict[ApprovalState, int] = {
    ApprovalState.APPROVED: 100,
    ApprovalState.IN_REVIEW: 80,
    ApprovalState.VALIDATING: 70,
    ApprovalState.PROPOSED: 60,
    ApprovalState.CLASSIFIED: 50,
    ApprovalState.CAPTURED: 40,
    ApprovalState.NEEDS_CLARIFICATION: 30,
    ApprovalState.CHANGES_REQUESTED: 25,
    ApprovalState.BLOCKED: 20,
    ApprovalState.STALE: 10,
    ApprovalState.SUPERSEDED: 5,
    ApprovalState.REJECTED: 2,
    ApprovalState.ARCHIVED: 1,
}

_INACTIVE_STATES: frozenset[ApprovalState] = frozenset(
    {
        ApprovalState.SUPERSEDED,
        ApprovalState.REJECTED,
        ApprovalState.ARCHIVED,
    }
)


class MemoryEngine:
    """Thread-safe, in-memory authoritative project knowledge store.

    Preserves immutable approved versions, enforces secret rejection,
    supports keyword/filter search with authority ranking, typed graph
    relationships, change-impact analysis, and conflict detection.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        # record_id -> ordered list of MemoryRecord versions (v1, v2, ...)
        self._records: dict[str, list[MemoryRecord]] = {}
        self._edges: list[MemoryEdge] = []

    @staticmethod
    def _coerce_category(category: MemoryCategory | str) -> MemoryCategory:
        if isinstance(category, MemoryCategory):
            return category
        return MemoryCategory(category)

    @staticmethod
    def _coerce_state(state: ApprovalState | str) -> ApprovalState:
        if isinstance(state, ApprovalState):
            return state
        return ApprovalState(state)

    @staticmethod
    def _coerce_evidence(evidence: EvidenceClassification | str) -> EvidenceClassification:
        if isinstance(evidence, EvidenceClassification):
            return evidence
        return EvidenceClassification(evidence)

    @staticmethod
    def _coerce_relation(relation: RelationType | str) -> RelationType:
        if isinstance(relation, RelationType):
            return relation
        return RelationType(relation)

    @staticmethod
    def _validate_no_secrets(*texts: str) -> None:
        for text in texts:
            if _contains_secret(text):
                raise SecretRejectedError(
                    "Potential secret or credential detected; route secrets to CredentialManager instead of MemoryEngine."
                )

    def create_record(
        self,
        *,
        project_id: str,
        category: MemoryCategory | str,
        title: str,
        content: str,
        summary: str = "",
        evidence_type: EvidenceClassification | str = EvidenceClassification.AGENT_INTERPRETATION,
        approval_state: ApprovalState | str = ApprovalState.PROPOSED,
        source_refs: list[str] | None = None,
        tags: list[str] | None = None,
        topic_key: str = "",
        author: str = "system",
        record_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        """Create a new version-1 memory record."""
        self._validate_no_secrets(title, summary, content)
        cat = self._coerce_category(category)
        state = self._coerce_state(approval_state)
        ev = self._coerce_evidence(evidence_type)
        rid = record_id or f"mem_{uuid.uuid4().hex[:12]}"
        now = _utc_now_iso()

        with self._lock:
            if rid in self._records:
                raise ValueError(f"Record '{rid}' already exists; use propose_update() to create a new version.")
            record = MemoryRecord(
                record_id=rid,
                project_id=project_id,
                category=cat,
                title=title,
                summary=summary or content[:160],
                content=content,
                version=1,
                approval_state=state,
                evidence_type=ev,
                source_refs=list(source_refs or []),
                tags=list(tags or []),
                topic_key=topic_key.strip().lower(),
                author=author,
                created_at=now,
                updated_at=now,
                approved_by=author if state == ApprovalState.APPROVED else None,
                approved_at=now if state == ApprovalState.APPROVED else None,
                metadata=copy.deepcopy(metadata or {}),
            )
            self._records[rid] = [record]
            return copy.deepcopy(record)

    def propose_update(
        self,
        record_id: str,
        *,
        title: str | None = None,
        summary: str | None = None,
        content: str | None = None,
        evidence_type: EvidenceClassification | str | None = None,
        source_refs: list[str] | None = None,
        tags: list[str] | None = None,
        topic_key: str | None = None,
        author: str = "agent",
        approval_state: ApprovalState | str = ApprovalState.PROPOSED,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        """Create a new immutable version for an existing record without overwriting history."""
        self._validate_no_secrets(title or "", summary or "", content or "")
        next_state = self._coerce_state(approval_state)
        if next_state == ApprovalState.APPROVED:
            raise ValueError("Updates must be proposed first and explicitly approved via approve_record().")

        with self._lock:
            versions = self._records.get(record_id)
            if not versions:
                raise KeyError(f"Unknown record_id: {record_id}")
            latest = versions[-1]
            now = _utc_now_iso()
            new_rec = MemoryRecord(
                record_id=record_id,
                project_id=latest.project_id,
                category=latest.category,
                title=title if title is not None else latest.title,
                summary=summary if summary is not None else (content[:160] if content is not None else latest.summary),
                content=content if content is not None else latest.content,
                version=latest.version + 1,
                approval_state=next_state,
                evidence_type=self._coerce_evidence(evidence_type) if evidence_type is not None else latest.evidence_type,
                source_refs=list(source_refs) if source_refs is not None else list(latest.source_refs),
                tags=list(tags) if tags is not None else list(latest.tags),
                topic_key=topic_key.strip().lower() if topic_key is not None else latest.topic_key,
                author=author,
                created_at=latest.created_at,
                updated_at=now,
                metadata=copy.deepcopy(metadata) if metadata is not None else copy.deepcopy(latest.metadata),
            )
            versions.append(new_rec)
            return copy.deepcopy(new_rec)

    def approve_record(
        self,
        record_id: str,
        *,
        approver: str,
        version: int | None = None,
    ) -> MemoryRecord:
        """Approve a record version and supersede any previously approved version."""
        if not approver or not approver.strip():
            raise ValueError("An explicit approver identity is required.")
        with self._lock:
            versions = self._records.get(record_id)
            if not versions:
                raise KeyError(f"Unknown record_id: {record_id}")
            target = self._find_version(versions, version)
            if target.approval_state == ApprovalState.REJECTED:
                raise ValueError(f"Cannot approve rejected record {record_id} v{target.version}.")

            now = _utc_now_iso()
            for rec in versions:
                if rec.version != target.version and rec.approval_state == ApprovalState.APPROVED:
                    rec.approval_state = ApprovalState.SUPERSEDED
                    rec.superseded_by_version = target.version
                    rec.updated_at = now

            target.approval_state = ApprovalState.APPROVED
            target.approved_by = approver
            target.approved_at = now
            target.updated_at = now
            return copy.deepcopy(target)

    def reject_record(
        self,
        record_id: str,
        *,
        reviewer: str,
        reason: str,
        version: int | None = None,
    ) -> MemoryRecord:
        """Reject a proposed record version while preserving rationale."""
        with self._lock:
            versions = self._records.get(record_id)
            if not versions:
                raise KeyError(f"Unknown record_id: {record_id}")
            target = self._find_version(versions, version)
            if target.approval_state == ApprovalState.APPROVED:
                raise ValueError("Cannot reject an already approved immutable version; propose a new version instead.")
            target.approval_state = ApprovalState.REJECTED
            target.rejection_reason = f"{reviewer}: {reason}"
            target.updated_at = _utc_now_iso()
            return copy.deepcopy(target)

    @staticmethod
    def _find_version(versions: list[MemoryRecord], version: int | None) -> MemoryRecord:
        if version is None:
            return versions[-1]
        for rec in versions:
            if rec.version == version:
                return rec
        raise KeyError(f"Version {version} not found for record {versions[0].record_id}")

    def get_record(self, record_id: str, version: int | None = None) -> MemoryRecord | None:
        with self._lock:
            versions = self._records.get(record_id)
            if not versions:
                return None
            if version is None:
                return copy.deepcopy(versions[-1])
            for rec in versions:
                if rec.version == version:
                    return copy.deepcopy(rec)
            return None

    def get_history(self, record_id: str) -> list[MemoryRecord]:
        with self._lock:
            versions = self._records.get(record_id, [])
            return [copy.deepcopy(rec) for rec in versions]

    def add_edge(
        self,
        source_id: str,
        target_id: str,
        relation_type: RelationType | str,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryEdge:
        """Create a typed relationship edge between two existing records."""
        rel = self._coerce_relation(relation_type)
        with self._lock:
            if source_id not in self._records:
                raise KeyError(f"Unknown source record_id: {source_id}")
            if target_id not in self._records:
                raise KeyError(f"Unknown target record_id: {target_id}")
            edge = MemoryEdge(
                source_id=source_id,
                target_id=target_id,
                relation_type=rel,
                metadata=copy.deepcopy(metadata or {}),
            )
            self._edges.append(edge)
            return edge

    def get_related(
        self,
        record_id: str,
        relation_type: RelationType | str | None = None,
    ) -> list[dict[str, Any]]:
        rel_filter = self._coerce_relation(relation_type) if relation_type is not None else None
        with self._lock:
            results: list[dict[str, Any]] = []
            for edge in self._edges:
                if rel_filter is not None and edge.relation_type != rel_filter:
                    continue
                if edge.source_id == record_id:
                    target = self.get_record(edge.target_id)
                    if target is not None:
                        results.append({"direction": "outgoing", "edge": edge.to_dict(), "record": target.to_dict()})
                elif edge.target_id == record_id:
                    source = self.get_record(edge.source_id)
                    if source is not None:
                        results.append({"direction": "incoming", "edge": edge.to_dict(), "record": source.to_dict()})
            return results

    def search(
        self,
        query: str = "",
        *,
        project_id: str | None = None,
        category: MemoryCategory | str | None = None,
        approval_state: ApprovalState | str | None = None,
        evidence_type: EvidenceClassification | str | None = None,
        tags: list[str] | None = None,
        include_superseded: bool = False,
        limit: int = 50,
    ) -> list[MemoryRecord]:
        """Search latest versions of records with authority and relevance ranking."""
        cat_filter = self._coerce_category(category) if category is not None else None
        state_filter = self._coerce_state(approval_state) if approval_state is not None else None
        ev_filter = self._coerce_evidence(evidence_type) if evidence_type is not None else None
        terms = [t.strip().lower() for t in query.split() if t.strip()]
        required_tags = {t.lower() for t in (tags or [])}

        scored: list[tuple[float, MemoryRecord]] = []
        with self._lock:
            for versions in self._records.values():
                rec = versions[-1]
                if project_id is not None and rec.project_id != project_id:
                    continue
                if cat_filter is not None and rec.category != cat_filter:
                    continue
                if state_filter is not None and rec.approval_state != state_filter:
                    continue
                if ev_filter is not None and rec.evidence_type != ev_filter:
                    continue
                if not include_superseded and rec.approval_state in _INACTIVE_STATES:
                    continue
                if required_tags and not required_tags.issubset({t.lower() for t in rec.tags}):
                    continue

                haystack = f"{rec.title}\n{rec.summary}\n{rec.content}\n{' '.join(rec.tags)}".lower()
                if terms:
                    matches = sum(1 for term in terms if term in haystack)
                    if matches == 0:
                        continue
                    relevance = matches / len(terms)
                else:
                    relevance = 1.0

                authority = _AUTHORITY_RANK.get(rec.approval_state, 0) / 100.0
                score = relevance * 10.0 + authority
                scored.append((score, copy.deepcopy(rec)))

        scored.sort(key=lambda item: (item[0], item[1].updated_at), reverse=True)
        return [item[1] for item in scored[:limit]]

    def detect_conflicts(self, project_id: str | None = None) -> list[MemoryConflict]:
        """Detect explicit contradictions, competing active topic records, and stale links."""
        conflicts: list[MemoryConflict] = []
        seen_pairs: set[tuple[str, str, str]] = set()

        with self._lock:
            latest_by_id: dict[str, MemoryRecord] = {
                rid: versions[-1]
                for rid, versions in self._records.items()
                if project_id is None or versions[-1].project_id == project_id
            }

            # 1. Explicit contradicts edges between active records
            for edge in self._edges:
                if edge.relation_type != RelationType.CONTRADICTS:
                    continue
                rec_a = latest_by_id.get(edge.source_id)
                rec_b = latest_by_id.get(edge.target_id)
                if rec_a and rec_b:
                    if rec_a.approval_state not in _INACTIVE_STATES and rec_b.approval_state not in _INACTIVE_STATES:
                        pair = tuple(sorted((rec_a.record_id, rec_b.record_id)))
                        key = (pair[0], pair[1], "explicit_contradiction")
                        if key not in seen_pairs:
                            seen_pairs.add(key)
                            conflicts.append(
                                MemoryConflict(
                                    conflict_id=f"conf_{uuid.uuid4().hex[:8]}",
                                    project_id=rec_a.project_id,
                                    record_a_id=rec_a.record_id,
                                    record_b_id=rec_b.record_id,
                                    reason=f"Explicit contradiction edge between '{rec_a.title}' and '{rec_b.title}'.",
                                    severity="HIGH",
                                )
                            )

            # 2. Competing active records sharing the same (project_id, category, topic_key)
            by_topic: dict[tuple[str, str, str], list[MemoryRecord]] = {}
            for rec in latest_by_id.values():
                if rec.approval_state in _INACTIVE_STATES:
                    continue
                if rec.topic_key:
                    tkey = (rec.project_id, rec.category.value, rec.topic_key)
                    by_topic.setdefault(tkey, []).append(rec)

            for (_, cat, topic), group in by_topic.items():
                if len(group) < 2:
                    continue
                for i in range(len(group)):
                    for j in range(i + 1, len(group)):
                        a, b = group[i], group[j]
                        if a.content.strip() != b.content.strip():
                            pair = tuple(sorted((a.record_id, b.record_id)))
                            key = (pair[0], pair[1], "topic_conflict")
                            if key not in seen_pairs:
                                seen_pairs.add(key)
                                conflicts.append(
                                    MemoryConflict(
                                        conflict_id=f"conf_{uuid.uuid4().hex[:8]}",
                                        project_id=a.project_id,
                                        record_a_id=a.record_id,
                                        record_b_id=b.record_id,
                                        reason=(
                                            f"Competing active {cat} records on topic '{topic}': "
                                            f"'{a.title}' ({a.approval_state.value}) vs '{b.title}' ({b.approval_state.value})."
                                        ),
                                        severity="HIGH"
                                        if (
                                            a.approval_state == ApprovalState.APPROVED
                                            or b.approval_state == ApprovalState.APPROVED
                                        )
                                        else "MEDIUM",
                                    )
                                )

            # 3. Active records depending on rejected/superseded records
            for edge in self._edges:
                if edge.relation_type not in (RelationType.DEPENDS_ON, RelationType.DERIVED_FROM, RelationType.IMPLEMENTS):
                    continue
                src = latest_by_id.get(edge.source_id)
                tgt = latest_by_id.get(edge.target_id)
                if src and tgt and src.approval_state not in _INACTIVE_STATES and tgt.approval_state in _INACTIVE_STATES:
                    key = (src.record_id, tgt.record_id, "stale_dependency")
                    if key not in seen_pairs:
                        seen_pairs.add(key)
                        conflicts.append(
                            MemoryConflict(
                                conflict_id=f"conf_{uuid.uuid4().hex[:8]}",
                                project_id=src.project_id,
                                record_a_id=src.record_id,
                                record_b_id=tgt.record_id,
                                reason=(
                                    f"Active record '{src.title}' {edge.relation_type.value} "
                                    f"{tgt.approval_state.value.lower()} record '{tgt.title}'."
                                ),
                                severity="MEDIUM",
                            )
                        )

        return conflicts

    def analyze_change_impact(self, record_id: str) -> list[str]:
        """Return record IDs that transitively depend on record_id."""
        impacted: list[str] = []
        visited: set[str] = {record_id}
        queue: list[str] = [record_id]
        impact_relations = {
            RelationType.DEPENDS_ON,
            RelationType.DERIVED_FROM,
            RelationType.IMPLEMENTS,
        }

        with self._lock:
            while queue:
                current = queue.pop(0)
                for edge in self._edges:
                    if edge.target_id == current and edge.relation_type in impact_relations:
                        if edge.source_id not in visited:
                            visited.add(edge.source_id)
                            impacted.append(edge.source_id)
                            queue.append(edge.source_id)
        return impacted

    def run_quality_checks(self, project_id: str | None = None) -> dict[str, Any]:
        """Run memory governance and consistency checks (doc 09 / sec 26)."""
        conflicts = self.detect_conflicts(project_id=project_id)
        missing_provenance: list[str] = []
        unapproved_count = 0
        total_records = 0

        with self._lock:
            for versions in self._records.values():
                rec = versions[-1]
                if project_id is not None and rec.project_id != project_id:
                    continue
                total_records += 1
                if not rec.source_refs and rec.evidence_type in (
                    EvidenceClassification.DIRECTLY_OBSERVED,
                    EvidenceClassification.DOCUMENTATION,
                ):
                    missing_provenance.append(rec.record_id)
                if rec.approval_state != ApprovalState.APPROVED:
                    unapproved_count += 1

        return {
            "project_id": project_id,
            "total_records": total_records,
            "unapproved_records": unapproved_count,
            "conflicts": [c.to_dict() for c in conflicts],
            "missing_provenance": missing_provenance,
            "healthy": len(conflicts) == 0 and len(missing_provenance) == 0,
        }

    # --- Read-only MCP-compatible query helpers (doc 09) ---

    def get_summary(self, project_id: str | None = None) -> dict[str, Any]:
        with self._lock:
            records = [
                versions[-1]
                for versions in self._records.values()
                if project_id is None or versions[-1].project_id == project_id
            ]
            by_state: dict[str, int] = {}
            by_category: dict[str, int] = {}
            for rec in records:
                by_state[rec.approval_state.value] = by_state.get(rec.approval_state.value, 0) + 1
                by_category[rec.category.value] = by_category.get(rec.category.value, 0) + 1
            return {
                "project_id": project_id,
                "total_records": len(records),
                "total_edges": len(self._edges),
                "by_approval_state": by_state,
                "by_category": by_category,
                "conflicts_count": len(self.detect_conflicts(project_id=project_id)),
            }

    def get_decisions(self, project_id: str | None = None) -> list[dict[str, Any]]:
        decisions = self.search(project_id=project_id, category=MemoryCategory.DECISIONS, include_superseded=True)
        arch = self.search(project_id=project_id, category=MemoryCategory.ARCHITECTURE_DECISIONS, include_superseded=True)
        return [r.to_dict() for r in decisions + arch]

    def get_requirements(self, project_id: str | None = None) -> list[dict[str, Any]]:
        return [r.to_dict() for r in self.search(project_id=project_id, category=MemoryCategory.REQUIREMENTS)]

    def list_artifacts(self, project_id: str | None = None) -> list[dict[str, Any]]:
        return [r.to_dict() for r in self.search(project_id=project_id, limit=200)]

    def to_dict(self, project_id: str | None = None) -> dict[str, Any]:
        return {
            "summary": self.get_summary(project_id=project_id),
            "records": self.list_artifacts(project_id=project_id),
            "conflicts": [c.to_dict() for c in self.detect_conflicts(project_id=project_id)],
        }
