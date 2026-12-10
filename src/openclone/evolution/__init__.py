"""OpenClone Evolution Engine (OEE) package."""
from src.openclone.evolution.discovery import (
    CallableSourceAdapter,
    HttpJsonReleaseAdapter,
    RawDiscovery,
    SourceAdapter,
    SourceHealth,
)
from src.openclone.evolution.engine import EvolutionEngine
from src.openclone.evolution.feedback import FeedbackLoopEngine
from src.openclone.evolution.gap_detector import CapabilityGapDetector, GapProposal
from src.openclone.evolution.knowledge import KnowledgeEvolutionEngine
from src.openclone.evolution.reporting import DailyIntelligenceReporter
from src.openclone.evolution.scheduler import EvolutionScheduler, ScheduleConfig
from src.openclone.evolution.store import EvolutionStore
from src.openclone.evolution.verification import (
    CredibilityTier,
    EvaluatedDiscovery,
    SourceVerificationPipeline,
)

__all__ = [
    "CallableSourceAdapter",
    "CapabilityGapDetector",
    "CredibilityTier",
    "DailyIntelligenceReporter",
    "EvaluatedDiscovery",
    "EvolutionEngine",
    "EvolutionScheduler",
    "EvolutionStore",
    "FeedbackLoopEngine",
    "GapProposal",
    "HttpJsonReleaseAdapter",
    "KnowledgeEvolutionEngine",
    "RawDiscovery",
    "ScheduleConfig",
    "SourceAdapter",
    "SourceHealth",
    "SourceVerificationPipeline",
]
