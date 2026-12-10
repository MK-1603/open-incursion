"""
OpenClone Idea Intelligence & Product Discovery (IIPD) - Core Sub-Package.

Exposes the modular product intelligence suite for ingestion, category intelligence,
provenance governance, mathematical OIIS scoring, innovation strategies,
validation experiment generation, and evolution tracking.
"""

from .models import (
    EvidenceTier,
    ClaimImportance,
    FeatureTranche,
    EvidenceRecord,
    AssumptionRecord,
    ProductPhilosophyProfile,
    DimensionEvaluation,
    IdeaScorecard,
    FeatureProposal,
    ValidationExperiment,
    HumanApprovalDigest,
    RefinedProductIdea,
)
from .ingestion_discovery import CategoryDefinition, CATEGORY_REGISTRY, IdeaIngestionEngine
from .research_governance import ResearchGovernanceEngine
from .scoring_evaluation import OIISScoringEngine, DEFAULT_DIMENSION_WEIGHTS
from .innovation_strategy import InnovationStrategyEngine
from .validation_mvp import ValidationMVPEngine, CircularDependencyException
from .evolution_comparison import EvolutionComparisonEngine

__all__ = [
    "EvidenceTier",
    "ClaimImportance",
    "FeatureTranche",
    "EvidenceRecord",
    "AssumptionRecord",
    "ProductPhilosophyProfile",
    "DimensionEvaluation",
    "IdeaScorecard",
    "FeatureProposal",
    "ValidationExperiment",
    "HumanApprovalDigest",
    "RefinedProductIdea",
    "CategoryDefinition",
    "CATEGORY_REGISTRY",
    "IdeaIngestionEngine",
    "ResearchGovernanceEngine",
    "OIISScoringEngine",
    "DEFAULT_DIMENSION_WEIGHTS",
    "InnovationStrategyEngine",
    "ValidationMVPEngine",
    "CircularDependencyException",
    "EvolutionComparisonEngine",
]
