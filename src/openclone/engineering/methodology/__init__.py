"""OpenClone 20 Engineering Methodologies Lifecycle System."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Type, Union

from src.openclone.engineering.methodology.models import (
    ApplicationArchetype,
    BaseMethodology,
    MethodologyCategory,
    MethodologyContext,
    MethodologyId,
    MethodologyResult,
    infer_archetype,
    resolve_canonical_doc_path,
)
from src.openclone.engineering.methodology.foundation import (
    PRDCreationMethodology,
    DesignSpecMethodology,
    ArchitectureDesignMethodology,
    DatabaseDesignMethodology,
    ApiSpecMethodology,
    AgentsSpecMethodology,
)
from src.openclone.engineering.methodology.development import (
    ImplementationPlanningMethodology,
    ProjectSetupMethodology,
    FeatureDevelopmentMethodology,
    DatabaseBackendConnectionMethodology,
    AuthAuthorizationMethodology,
)
from src.openclone.engineering.methodology.quality import (
    McpConnectionMethodology,
    ExternalApiIntegrationMethodology,
    TestingQaMethodology,
    DebuggingRcaMethodology,
    SecurityAuditMethodology,
    CodeReviewRefactoringMethodology,
)
from src.openclone.engineering.methodology.operations import (
    DeploymentSetupMethodology,
    ProductionMonitoringMethodology,
    FinalProductionAuditMethodology,
)

logger = logging.getLogger("openclone.engineering.methodology")


class MethodologyRegistry:
    """Registry managing the catalog of all 20 OpenClone Engineering Methodologies."""

    def __init__(self) -> None:
        self._registry: Dict[MethodologyId, BaseMethodology] = {}
        self._register_defaults()

    def _register_defaults(self) -> None:
        """Register instances of all 20 canonical methodologies."""
        classes: List[Type[BaseMethodology]] = [
            # 1–6: Foundation
            PRDCreationMethodology,
            DesignSpecMethodology,
            ArchitectureDesignMethodology,
            DatabaseDesignMethodology,
            ApiSpecMethodology,
            AgentsSpecMethodology,
            # 7–11: Development
            ImplementationPlanningMethodology,
            ProjectSetupMethodology,
            FeatureDevelopmentMethodology,
            DatabaseBackendConnectionMethodology,
            AuthAuthorizationMethodology,
            # 12–17: Quality
            McpConnectionMethodology,
            ExternalApiIntegrationMethodology,
            TestingQaMethodology,
            DebuggingRcaMethodology,
            SecurityAuditMethodology,
            CodeReviewRefactoringMethodology,
            # 18–20: Operations
            DeploymentSetupMethodology,
            ProductionMonitoringMethodology,
            FinalProductionAuditMethodology,
        ]

        for cls in classes:
            instance = cls()
            self._registry[instance.methodology_id] = instance

    def register(self, methodology: BaseMethodology) -> None:
        """Register or override a methodology instance."""
        self._registry[methodology.methodology_id] = methodology

    def get(self, methodology_id: Union[MethodologyId, str]) -> Optional[BaseMethodology]:
        """Retrieve a methodology by ID enum or string name."""
        if isinstance(methodology_id, str):
            try:
                methodology_id = MethodologyId(methodology_id.upper())
            except ValueError:
                return None
        return self._registry.get(methodology_id)

    def list_all(self) -> List[BaseMethodology]:
        """List all 20 registered methodologies."""
        return list(self._registry.values())

    def list_by_category(self, category: Union[MethodologyCategory, str]) -> List[BaseMethodology]:
        """Filter registered methodologies by lifecycle category."""
        if isinstance(category, str):
            category = MethodologyCategory(category.upper())
        return [m for m in self._registry.values() if m.category == category]

    def execute(
        self,
        methodology_id: Union[MethodologyId, str],
        context: MethodologyContext,
    ) -> MethodologyResult:
        """Lookup and execute a methodology by ID."""
        methodology = self.get(methodology_id)
        if not methodology:
            raise KeyError(f"Unknown methodology ID: {methodology_id}")
        logger.info("Executing methodology %s with agent %s", methodology.methodology_id.value, methodology.primary_agent)
        return methodology.execute(context)

    def get_contract(self, methodology_id: Union[MethodologyId, str]) -> Optional[Dict[str, Any]]:
        """Return the schema and metadata contract for a methodology."""
        m = self.get(methodology_id)
        if not m:
            return None
        return {
            "methodology_id": m.methodology_id.value,
            "category": m.category.value,
            "primary_agent": m.primary_agent,
            "description": m.description,
        }


# Global singleton registry instance
default_methodology_registry = MethodologyRegistry()

__all__ = [
    # Models
    "ApplicationArchetype",
    "infer_archetype",
    "resolve_canonical_doc_path",
    "MethodologyId",
    "MethodologyCategory",
    "MethodologyContext",
    "MethodologyResult",
    "BaseMethodology",
    # Registry
    "MethodologyRegistry",
    "default_methodology_registry",
    # 1–6: Foundation
    "PRDCreationMethodology",
    "DesignSpecMethodology",
    "ArchitectureDesignMethodology",
    "DatabaseDesignMethodology",
    "ApiSpecMethodology",
    "AgentsSpecMethodology",
    # 7–11: Development
    "ImplementationPlanningMethodology",
    "ProjectSetupMethodology",
    "FeatureDevelopmentMethodology",
    "DatabaseBackendConnectionMethodology",
    "AuthAuthorizationMethodology",
    # 12–17: Quality
    "McpConnectionMethodology",
    "ExternalApiIntegrationMethodology",
    "TestingQaMethodology",
    "DebuggingRcaMethodology",
    "SecurityAuditMethodology",
    "CodeReviewRefactoringMethodology",
    # 18–20: Operations
    "DeploymentSetupMethodology",
    "ProductionMonitoringMethodology",
    "FinalProductionAuditMethodology",
]
