"""OpenClone UI/UX Engineering Intelligence System (v2.0).

Centralized subsystem providing professional-grade visual, structural, and lifecycle engineering:
- 16 Design Phases across 6 Stages
- Design Lifecycle Orchestrator with 3 Operating Modes (A: New Product, B: Redesign, C: Design-to-Code)
- 20 UI/UX Engineering Domains (v2.0 Master Taxonomy)
- 28 Outdated Design Anti-Patterns Registry & Static Scanner
- 6 Sequential Quality Checkpoints & Centralized Design Quality Gate
- 14 Modern Design Patterns Registry (Bento, Command Palette, Minimalist, Data-Dense)
- Complete 15 Canonical Operational UI States
- Specialized Engineering (AI UX, Data Visualization, Form UX, Platform Conventions)
- Post-Launch UX Intelligence & Continuous Optimization
- Granular Color, Typography, Spacing, Dimension, and Elevation Tokens
- Reusable Component Specifications with 15-State Operational Coverage
- 21 Specialized UI/UX Engineering Agent Roles
"""

from openclone.uiux.phases import (
    CANONICAL_DESIGN_PHASES,
    DesignPhaseDefinition,
    DesignPhaseId,
    DesignStageId,
    PhaseExecutionStatus,
)
from openclone.uiux.generator import (
    DesignDeliverableContext,
    DesignDeliverablesGenerator,
)
from openclone.uiux.orchestrator import (
    DesignLifecycleOrchestrator,
    DesignOperatingMode,
    LifecycleOrchestrationResult,
    PhaseExecutionRecord,
)
from openclone.uiux.domains import (
    CANONICAL_UIUX_DOMAINS,
    UIUXDomainDefinition,
    UIUXDomainId,
)
from openclone.uiux.anti_patterns import (
    CANONICAL_ANTI_PATTERNS,
    AntiPatternCategory,
    AntiPatternDefinition,
    AntiPatternFinding,
    AntiPatternScanner,
    AntiPatternSeverity,
)
from openclone.uiux.gate import (
    CheckpointEvaluationResult,
    DesignQualityGate,
    QualityCheckpointId,
    design_quality_gate,
)
from openclone.uiux.patterns import (
    CANONICAL_DESIGN_PATTERNS,
    ModernDesignPattern,
    PatternCategory,
)
from openclone.uiux.tokens import (
    BUTTON_DIMENSIONS,
    CANONICAL_SPACING_SCALE,
    CANONICAL_TYPOGRAPHY_SCALE,
    CANONICAL_UI_STATES,
    ColorEngine,
    ColorScaleStep,
    ColorToken,
    CONTAINER_MAX_WIDTHS,
    ELEVATION_SHADOWS,
    INPUT_DIMENSIONS,
    InteractionState,
    OKLCHColor,
    SPECULAR_TOP_LIGHT,
    TypographyToken,
    UIState,
    UIStateSpecification,
)
from openclone.uiux.components import (
    CANONICAL_COMPONENT_CATALOG,
    ComponentCategory,
    ComponentSpec,
)
from openclone.uiux.workflows import (
    CANONICAL_UIUX_WORKFLOWS,
    UIUXWorkflow,
    UIUXWorkflowType,
    WorkflowStep,
)
from openclone.uiux.quality import (
    QualityFinding,
    QualityScorecard,
    QualitySeverity,
    UIUXQualityAuditor,
)
from openclone.uiux.specialized import (
    AIUXSpecification,
    CANONICAL_CHART_SPECS,
    CANONICAL_PLATFORM_SPECS,
    DataVizChartSpec,
    FormUXRules,
    PlatformUXSpec,
    TargetPlatform,
)
from openclone.uiux.analytics import (
    DesignImprovementProposal,
    PostLaunchUXIntelligenceEngine,
    UXInteractionTelemetry,
    UXIssueCategory,
)
from openclone.uiux.registry import (
    CANONICAL_UIUX_AGENTS,
    UIUXEngineeringRegistry,
    UIUXSpecialistAgent,
    uiux_registry,
)
from openclone.uiux.ecosystem import (
    UIAnalysisReport,
    UIComponentEntry,
    UIEntryKind,
    UIIntegrationMethod,
    UIIntegrationPlan,
    UILibraryAvailability,
    UILibraryDescriptor,
    UILicenseType,
    UIVerifiedInterfaces,
    UILibraryRegistry,
    UIDiscoveryEngine,
    UIAnalysisEngine,
    UIPreviewEngine,
    UIIntegrationEngine,
    UIIntelligenceSystem,
    get_ui_intelligence_system,
)

__all__ = [
    # Lifecycle Phases & Stages
    "CANONICAL_DESIGN_PHASES",
    "DesignPhaseDefinition",
    "DesignPhaseId",
    "DesignStageId",
    "PhaseExecutionStatus",
    "DesignDeliverableContext",
    "DesignDeliverablesGenerator",
    "DesignLifecycleOrchestrator",
    "DesignOperatingMode",
    "LifecycleOrchestrationResult",
    "PhaseExecutionRecord",
    # Domains & Architecture
    "CANONICAL_UIUX_DOMAINS",
    "UIUXDomainDefinition",
    "UIUXDomainId",
    # Anti-Patterns & Quality Gate
    "CANONICAL_ANTI_PATTERNS",
    "AntiPatternCategory",
    "AntiPatternDefinition",
    "AntiPatternFinding",
    "AntiPatternScanner",
    "AntiPatternSeverity",
    "QualityCheckpointId",
    "CheckpointEvaluationResult",
    "DesignQualityGate",
    "design_quality_gate",
    # Modern Design Patterns
    "CANONICAL_DESIGN_PATTERNS",
    "ModernDesignPattern",
    "PatternCategory",
    # 15 Operational States
    "UIState",
    "UIStateSpecification",
    "CANONICAL_UI_STATES",
    "InteractionState",
    # Specialized Engineering & Analytics
    "AIUXSpecification",
    "DataVizChartSpec",
    "CANONICAL_CHART_SPECS",
    "FormUXRules",
    "TargetPlatform",
    "PlatformUXSpec",
    "CANONICAL_PLATFORM_SPECS",
    "UXInteractionTelemetry",
    "DesignImprovementProposal",
    "UXIssueCategory",
    "PostLaunchUXIntelligenceEngine",
    # Tokens & Scales
    "ColorEngine",
    "ColorScaleStep",
    "ColorToken",
    "OKLCHColor",
    "TypographyToken",
    "CANONICAL_TYPOGRAPHY_SCALE",
    "CANONICAL_SPACING_SCALE",
    "BUTTON_DIMENSIONS",
    "INPUT_DIMENSIONS",
    "CONTAINER_MAX_WIDTHS",
    "ELEVATION_SHADOWS",
    "SPECULAR_TOP_LIGHT",
    "ComponentCategory",
    "ComponentSpec",
    "CANONICAL_COMPONENT_CATALOG",
    "UIUXWorkflowType",
    "WorkflowStep",
    "UIUXWorkflow",
    "CANONICAL_UIUX_WORKFLOWS",
    "QualitySeverity",
    "QualityFinding",
    "QualityScorecard",
    "UIUXQualityAuditor",
    "UIUXSpecialistAgent",
    "CANONICAL_UIUX_AGENTS",
    "UIUXEngineeringRegistry",
    "uiux_registry",
    # UI Intelligence System (External Component Ecosystems)
    "UIAnalysisReport",
    "UIComponentEntry",
    "UIEntryKind",
    "UIIntegrationMethod",
    "UIIntegrationPlan",
    "UILibraryAvailability",
    "UILibraryDescriptor",
    "UILicenseType",
    "UIVerifiedInterfaces",
    "UILibraryRegistry",
    "UIDiscoveryEngine",
    "UIAnalysisEngine",
    "UIPreviewEngine",
    "UIIntegrationEngine",
    "UIIntelligenceSystem",
    "get_ui_intelligence_system",
]
