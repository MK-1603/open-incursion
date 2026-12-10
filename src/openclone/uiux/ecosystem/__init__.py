"""Centralized UI Intelligence System for external UI component ecosystem discovery, evaluation, preview, and integration."""

from openclone.uiux.ecosystem.models import (
    UIAnalysisReport,
    UIComponentEntry,
    UIEntryKind,
    UIIntegrationMethod,
    UIIntegrationPlan,
    UILibraryAvailability,
    UILibraryDescriptor,
    UILicenseType,
    UIVerifiedInterfaces,
)
from openclone.uiux.ecosystem.library_registry import UILibraryRegistry
from openclone.uiux.ecosystem.discovery import UIDiscoveryEngine
from openclone.uiux.ecosystem.analyzer import UIAnalysisEngine
from openclone.uiux.ecosystem.preview import UIPreviewEngine
from openclone.uiux.ecosystem.integrator import UIIntegrationEngine
from openclone.uiux.ecosystem.engine import UIIntelligenceSystem, get_ui_intelligence_system

__all__ = [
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
