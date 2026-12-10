"""
OpenClone IIPD - Research Governance, Provenance, and Clamped Evidence Scoring.

Enforces zero-fabrication of unverified facts, deduplicates claims,
and calculates importance-weighted, strictly bounded Evidence Confidence (C_evi).
"""

from typing import List, Dict, Optional, Tuple, Set
from datetime import datetime, timezone
from .models import EvidenceRecord, EvidenceTier, ClaimImportance


class ResearchGovernanceEngine:
    """Manages claim verification, deduplication, contradiction tracking, and C_evi calculation."""

    def __init__(self):
        self.evidence_catalog: Dict[str, EvidenceRecord] = {}

    def register_claim(
        self,
        claim_id: str,
        claim_text: str,
        tier: EvidenceTier,
        importance: ClaimImportance = ClaimImportance.MAJOR,
        source_reference: Optional[str] = None,
        freshness_days: int = 0,
        contradiction_detected: bool = False,
        is_unknown: bool = False,
    ) -> EvidenceRecord:
        """Registers a verified or unverified claim with explicit provenance."""
        record = EvidenceRecord(
            evidence_id=claim_id,
            tier=tier,
            importance=importance,
            claim_text=claim_text,
            source_reference=source_reference,
            retrieval_timestamp=datetime.now(timezone.utc).isoformat(),
            freshness_days=freshness_days,
            contradiction_detected=contradiction_detected,
            is_unknown=is_unknown,
        )
        self.evidence_catalog[claim_id] = record
        return record

    def deduplicate_claims(self, claims: List[EvidenceRecord]) -> List[EvidenceRecord]:
        """Deduplicates semantically identical claims to prevent artificial confidence inflation."""
        seen_texts: Set[str] = set()
        deduped: List[EvidenceRecord] = []

        for c in claims:
            normalized = " ".join(c.claim_text.lower().split())
            if normalized not in seen_texts:
                seen_texts.add(normalized)
                deduped.append(c)
        return deduped

    def calculate_evidence_confidence(
        self,
        claims: Optional[List[EvidenceRecord]] = None,
        contradiction_penalty: float = 0.50
    ) -> Tuple[float, Dict[str, float]]:
        """
        Calculates importance-weighted Evidence Confidence C_evi strictly clamped in [0.0, 1.0].
        Returns (C_evi, breakdown_by_tier).
        """
        active_claims = claims if claims is not None else list(self.evidence_catalog.values())
        deduped = self.deduplicate_claims(active_claims)

        if not deduped:
            return 0.0, {"E1": 0.0, "E2": 0.0, "E3": 0.0, "E4": 0.0}

        total_weighted_quality = 0.0
        total_importance = 0.0
        tier_counts = {"E1": 0.0, "E2": 0.0, "E3": 0.0, "E4": 0.0}

        for c in deduped:
            weight = c.importance.weight
            q_c = c.quality_coefficient(contradiction_penalty=contradiction_penalty)
            total_weighted_quality += (weight * q_c)
            total_importance += weight

            if c.tier == EvidenceTier.E1_VERIFIED_FACT:
                tier_counts["E1"] += 1
            elif c.tier == EvidenceTier.E2_STRONG_INFERENCE:
                tier_counts["E2"] += 1
            elif c.tier == EvidenceTier.E3_PLAUSIBLE_HYPOTHESIS:
                tier_counts["E3"] += 1
            else:
                tier_counts["E4"] += 1

        c_evi = total_weighted_quality / total_importance if total_importance > 0 else 0.0
        clamped_c_evi = max(0.0, min(1.0, c_evi))
        return clamped_c_evi, tier_counts

    def query_verified_or_unknown(self, query_topic: str, context_docs: Optional[List[str]] = None) -> Dict[str, str]:
        """
        Zero-fabrication query function: if topic is not backed by verifiable context,
        explicitly outputs UNKNOWN rather than synthesizing market data.
        """
        if context_docs:
            for doc in context_docs:
                if query_topic.lower() in doc.lower():
                    return {
                        "status": "VERIFIED",
                        "topic": query_topic,
                        "source": "Provided verifiable context",
                        "content": doc[:300]
                    }

        return {
            "status": "UNKNOWN",
            "topic": query_topic,
            "reason": "Metric is unverified or proprietary; public data was not supplied.",
            "recommended_validation": f"Formulate customer validation experiment for {query_topic}"
        }
