"""
OpenClone Engineering Intelligence System Package.
"""

from .models import (
    MasterSector,
    KnowledgeType,
    KnowledgeMaturity,
    KnowledgeSourceRef,
    KnowledgeUnit,
)
from .graph import KnowledgeGraphEngine
from .capabilities import (
    EngineeringCapability,
    CapabilityRegistry,
)
from .epse import (
    ProblemCategory,
    SolutionAlternative,
    ProblemSolvingPlan,
    EngineeringProblemSolvingEngine,
)
from .manager import EngineeringIntelligenceSystem
from .taxonomy import (
    EngineeringDomain,
    EngineeringDomainRegistry,
    DomainDescriptor,
)
from .roles import (
    EngineeringRole,
    EngineeringRoleRegistry,
)
from .skills import (
    EngineeringSkill,
    EngineeringSkillRegistry,
)
from .technologies import (
    TechnologyItem,
    TechnologyCategory,
    TechnologyCatalogRegistry,
)
from .docs import (
    CanonicalDocType,
    DocValidationResult,
    DriftReport,
    DriftSeverity,
    RequirementTrace,
    CanonicalDocumentValidator,
    RequirementTracer,
    DocumentationSynchronizer,
)
from src.openclone.engineering.methodology import (
    MethodologyId,
    MethodologyCategory,
    MethodologyContext,
    MethodologyResult,
    BaseMethodology,
    MethodologyRegistry,
    default_methodology_registry,
)

__all__ = [
    "MasterSector",
    "KnowledgeType",
    "KnowledgeMaturity",
    "KnowledgeSourceRef",
    "KnowledgeUnit",
    "KnowledgeGraphEngine",
    "EngineeringCapability",
    "CapabilityRegistry",
    "ProblemCategory",
    "SolutionAlternative",
    "ProblemSolvingPlan",
    "EngineeringProblemSolvingEngine",
    "EngineeringIntelligenceSystem",
    "EngineeringDomain",
    "EngineeringDomainRegistry",
    "DomainDescriptor",
    "EngineeringRole",
    "EngineeringRoleRegistry",
    "EngineeringSkill",
    "EngineeringSkillRegistry",
    "TechnologyItem",
    "TechnologyCategory",
    "TechnologyCatalogRegistry",
    "CanonicalDocType",
    "DocValidationResult",
    "DriftReport",
    "DriftSeverity",
    "RequirementTrace",
    "CanonicalDocumentValidator",
    "RequirementTracer",
    "DocumentationSynchronizer",
    "MethodologyId",
    "MethodologyCategory",
    "MethodologyContext",
    "MethodologyResult",
    "BaseMethodology",
    "MethodologyRegistry",
    "default_methodology_registry",
]
