"""
OpenClone Idea Intelligence & Product Discovery (IIPD) - Unified Data Models.

Defines all immutable contracts, evidence tiers, approval digests, and
feature proposals for product discovery.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Any
from datetime import datetime


class EvidenceTier(str, Enum):
    """Four-tier provenance taxonomy for research and claims."""
    E1_VERIFIED_FACT = "E1_VERIFIED_FACT"
    E2_STRONG_INFERENCE = "E2_STRONG_INFERENCE"
    E3_PLAUSIBLE_HYPOTHESIS = "E3_PLAUSIBLE_HYPOTHESIS"
    E4_UNVERIFIED_ASSUMPTION = "E4_UNVERIFIED_ASSUMPTION"


class ClaimImportance(str, Enum):
    """Architectural importance weighting for evidence aggregation."""
    CRITICAL = "CRITICAL"   # Weight 4.0
    MAJOR = "MAJOR"         # Weight 2.0
    MINOR = "MINOR"         # Weight 1.0

    @property
    def weight(self) -> float:
        if self == ClaimImportance.CRITICAL:
            return 4.0
        elif self == ClaimImportance.MAJOR:
            return 2.0
        return 1.0


class FeatureTranche(str, Enum):
    """MVP delivery tranches calculated by VER priorization."""
    CORE_MVP = "CORE_MVP"
    POST_MVP = "POST_MVP"
    FUTURE_HORIZON = "FUTURE_HORIZON"
    REJECTED = "REJECTED"


@dataclass
class EvidenceRecord:
    """A verified factual or inferred unit of product evidence."""
    evidence_id: str
    tier: EvidenceTier
    importance: ClaimImportance
    claim_text: str
    source_reference: Optional[str]
    retrieval_timestamp: str  # ISO-8601
    freshness_days: int = 0
    contradiction_detected: bool = False
    is_unknown: bool = False

    def quality_coefficient(self, contradiction_penalty: float = 0.0) -> float:
        """Computes clamped claim quality coefficient Q_c in [0.0, 1.0]."""
        if self.is_unknown or self.tier == EvidenceTier.E4_UNVERIFIED_ASSUMPTION:
            return 0.0

        # Tier multiplier
        t_mult = 1.0 if self.tier == EvidenceTier.E1_VERIFIED_FACT else (
            0.7 if self.tier == EvidenceTier.E2_STRONG_INFERENCE else 0.3
        )

        # Freshness discount
        f_mult = 1.0 if self.freshness_days < 180 else (
            0.8 if self.freshness_days <= 365 else 0.5
        )

        # Source reliability
        is_primary = bool(self.source_reference and any(
            x in self.source_reference.lower() for x in [".gov", ".edu", "github.com", "docs.", "rfc", "api"]
        ))
        r_mult = 1.0 if is_primary else 0.8

        # Contradiction factor
        c_factor = 1.0 - max(0.0, min(0.75, contradiction_penalty if self.contradiction_detected else 0.0))

        raw_q = t_mult * f_mult * r_mult * c_factor
        return max(0.0, min(1.0, raw_q))


@dataclass
class AssumptionRecord:
    """An unverified premise that carries architectural risk."""
    assumption_id: str
    statement: str
    impact_if_false: str
    importance: ClaimImportance
    validation_status: str = "PENDING"  # PENDING, VALIDATED, INVALIDATED
    linked_experiment_id: Optional[str] = None


@dataclass
class ProductPhilosophyProfile:
    """User-controlled product philosophy separating preferences from hard constraints."""
    profile_id: str
    product_preferences: Dict[str, Any] = field(default_factory=dict)
    technical_preferences: Dict[str, Any] = field(default_factory=dict)
    hard_constraints: Dict[str, Any] = field(default_factory=dict)
    simplicity_bias: bool = True  # Defaults to subtractive innovation


@dataclass
class DimensionEvaluation:
    """Evaluation score and rationale for a single OIIS dimension."""
    dimension_name: str
    score: Optional[float]  # 0.0 to 100.0, or None if unassessed
    weight: float
    rationale: str
    supporting_evidence_ids: List[str] = field(default_factory=list)


@dataclass
class IdeaScorecard:
    """Tripartite OpenClone Idea Intelligence Scorecard."""
    opportunity_score: Optional[float]  # Sopp* (None if coverage == 0)
    evaluation_coverage: float          # Cov in [0.0, 1.0]
    unassessed_dimensions: List[str]
    evidence_confidence: float          # Cevi in [0.0, 1.0]
    execution_readiness: float          # Rexec in (0.0, 100.0]
    philosophy_alignment: float         # Aphil in [0.0, 1.0]
    dimension_evaluations: Dict[str, DimensionEvaluation]
    critical_blockers: List[str]
    evaluated_at: str                   # ISO-8601


@dataclass
class FeatureProposal:
    """An evaluated product feature with dependency and estimation metadata."""
    feature_id: str
    title: str
    description: str
    target_persona_id: str
    solved_problem_id: str
    customer_value: float       # 1.0 to 5.0
    business_value: float       # 1.0 to 5.0
    technical_effort: float     # 1.0 to 5.0
    risk_factor: float          # 1.0 to 3.0
    dependencies: List[str]     # IDs of prerequisite features
    ver_score: float = 0.0
    tranche: FeatureTranche = FeatureTranche.CORE_MVP
    is_subtractive_recommendation: bool = False
    is_estimated: bool = False  # True if effort/risk were defaulted
    estimation_confidence: float = 1.0
    diagnostic_warnings: List[str] = field(default_factory=list)


@dataclass
class ValidationExperiment:
    """Actionable falsifiable test designed to de-risk an E4 assumption."""
    experiment_id: str
    target_hypothesis_id: str
    hypothesis_statement: str
    target_persona: str
    experiment_type: str        # SMOKE_TEST, CUSTOMER_INTERVIEW, PROTOTYPE, CONCIERGE
    procedure_steps: List[str]
    metric_to_track: str
    success_threshold: str
    failure_threshold: str
    estimated_hours: int
    status: str = "DRAFT"       # DRAFT, IN_PROGRESS, PASSED, FAILED


@dataclass(frozen=True)
class HumanApprovalDigest:
    """Cryptographic authorization digest for Stage 1 or Stage 2 gating."""
    approval_id: str
    nonce: str
    blueprint_id: str
    blueprint_version: int
    canonical_blueprint_hash: str
    authorized_actor: str
    key_id: str
    execution_scope: str        # "PRODUCT_BLUEPRINT_REVIEW" | "FULL_EXECUTION"
    issued_at: str
    expires_at: str
    signature_algorithm: str    # "HMAC-SHA256" | "Ed25519"
    signature: str
    revoked: bool = False


@dataclass
class RefinedProductIdea:
    """Consolidated master product discovery container."""
    idea_id: str
    version: int
    raw_prompt: str
    refined_title: str
    primary_category: str
    secondary_categories: List[str]
    scorecard: IdeaScorecard
    assumptions: List[AssumptionRecord]
    features: List[FeatureProposal]
    experiments: List[ValidationExperiment]
    created_at: str
    updated_at: str
    audit_hash: str = ""
