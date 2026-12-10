"""Data models and contracts for OpenClone UI Intelligence System."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class UIIntegrationMethod(str, Enum):
    OFFICIAL_MCP = "official_mcp"
    COMMUNITY_MCP = "community_mcp"
    CLI_INSTALL = "cli_install"
    NPM_PACKAGE = "npm_package"
    SHADCN_REGISTRY = "shadcn_registry"
    DIRECT_SOURCE_IMPORT = "direct_source_import"
    PUBLIC_REST_API = "public_rest_api"


class UILicenseType(str, Enum):
    MIT = "MIT"
    FREEMIUM_COMMERCIAL_OK = "Freemium (Free OSS + Paid Pro)"
    OPEN_SNIPPETS_PAID_TEMPLATES = "Free Snippets + Paid Per-Template"
    PROPRIETARY = "Proprietary"


class UIEntryKind(str, Enum):
    COMPONENT = "component"
    SECTION = "section"
    TEMPLATE = "template"
    ANIMATION = "animation"
    ADMIN_BLOCK = "admin_block"


class UILibraryAvailability(str, Enum):
    PUBLIC_AVAILABLE = "PUBLIC_AVAILABLE"
    FREEMIUM_GATED = "FREEMIUM_GATED"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass
class UIVerifiedInterfaces:
    """Explicitly verified endpoint/interface flags to avoid assuming undocumented APIs or MCPs."""
    has_public_rest_api: bool = False
    has_official_mcp: bool = False
    mcp_endpoint_or_command: Optional[str] = None
    has_community_mcp: bool = False
    community_mcp_command: Optional[str] = None
    has_cli: bool = False
    cli_command_template: Optional[str] = None
    has_npm_package: bool = False
    npm_package_name: Optional[str] = None
    has_shadcn_registry: bool = False
    shadcn_registry_pattern: Optional[str] = None
    has_direct_source: bool = True
    source_repo_url: Optional[str] = None
    verification_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "has_public_rest_api": self.has_public_rest_api,
            "has_official_mcp": self.has_official_mcp,
            "mcp_endpoint_or_command": self.mcp_endpoint_or_command,
            "has_community_mcp": self.has_community_mcp,
            "community_mcp_command": self.community_mcp_command,
            "has_cli": self.has_cli,
            "cli_command_template": self.cli_command_template,
            "has_npm_package": self.has_npm_package,
            "npm_package_name": self.npm_package_name,
            "has_shadcn_registry": self.has_shadcn_registry,
            "shadcn_registry_pattern": self.shadcn_registry_pattern,
            "has_direct_source": self.has_direct_source,
            "source_repo_url": self.source_repo_url,
            "verification_notes": self.verification_notes,
        }


@dataclass
class UILibraryDescriptor:
    """Central registry entry describing an external or internal UI ecosystem."""
    library_id: str
    name: str
    source_url: str
    description: str
    integration_methods: List[UIIntegrationMethod]
    verified_interfaces: UIVerifiedInterfaces
    supported_frameworks: List[str]
    styling_technologies: List[str]
    component_categories: List[str]
    dependencies: List[str]
    license_type: UILicenseType
    license_summary: str
    commercial_allowed: bool = True
    attribution_required: bool = False
    redistribution_restricted: bool = True
    auth_required: bool = False
    availability: UILibraryAvailability = UILibraryAvailability.PUBLIC_AVAILABLE
    pricing_model: str = "free"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "library_id": self.library_id,
            "name": self.name,
            "source_url": self.source_url,
            "description": self.description,
            "integration_methods": [m.value for m in self.integration_methods],
            "verified_interfaces": self.verified_interfaces.to_dict(),
            "supported_frameworks": self.supported_frameworks,
            "styling_technologies": self.styling_technologies,
            "component_categories": self.component_categories,
            "dependencies": self.dependencies,
            "license_type": self.license_type.value,
            "license_summary": self.license_summary,
            "commercial_allowed": self.commercial_allowed,
            "attribution_required": self.attribution_required,
            "redistribution_restricted": self.redistribution_restricted,
            "auth_required": self.auth_required,
            "availability": self.availability.value,
            "pricing_model": self.pricing_model,
            "metadata": self.metadata,
        }


@dataclass
class UIComponentEntry:
    """Indexed UI component, section, template, animation, or admin block from a library."""
    component_id: str
    library_id: str
    name: str
    entry_kind: UIEntryKind
    category: str
    description: str
    frameworks: List[str]
    styling: List[str]
    animation_tags: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    license_tier: str = "free"
    commercial_safe: bool = True
    source_url: str = ""
    cli_target: Optional[str] = None
    registry_url: Optional[str] = None
    preview_supported: bool = True
    preview_markup: str = ""
    preview_styles: str = ""
    responsive_breakpoints: List[str] = field(default_factory=lambda: ["sm", "md", "lg"])
    accessibility_features: List[str] = field(default_factory=list)
    estimated_bundle_kb: float = 4.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "component_id": self.component_id,
            "library_id": self.library_id,
            "name": self.name,
            "entry_kind": self.entry_kind.value,
            "category": self.category,
            "description": self.description,
            "frameworks": self.frameworks,
            "styling": self.styling,
            "animation_tags": self.animation_tags,
            "dependencies": self.dependencies,
            "license_tier": self.license_tier,
            "commercial_safe": self.commercial_safe,
            "source_url": self.source_url,
            "cli_target": self.cli_target,
            "registry_url": self.registry_url,
            "preview_supported": self.preview_supported,
            "responsive_breakpoints": self.responsive_breakpoints,
            "accessibility_features": self.accessibility_features,
            "estimated_bundle_kb": self.estimated_bundle_kb,
        }


@dataclass
class UIAnalysisReport:
    """Multi-dimensional evaluation report for a UI component or code snippet."""
    target_id: str
    library_id: str
    visual_quality_score: float
    anti_slop_passed: bool
    grid_compliance_pct: float
    framework_compatibility: Dict[str, Any]
    responsive_score: float
    accessibility_score: float
    performance_score: float
    dependency_audit: Dict[str, Any]
    license_audit: Dict[str, Any]
    security_scan: Dict[str, Any]
    overall_score: float
    approved_for_integration: bool
    recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_id": self.target_id,
            "library_id": self.library_id,
            "visual_quality_score": round(self.visual_quality_score, 1),
            "anti_slop_passed": self.anti_slop_passed,
            "grid_compliance_pct": round(self.grid_compliance_pct, 1),
            "framework_compatibility": self.framework_compatibility,
            "responsive_score": round(self.responsive_score, 1),
            "accessibility_score": round(self.accessibility_score, 1),
            "performance_score": round(self.performance_score, 1),
            "dependency_audit": self.dependency_audit,
            "license_audit": self.license_audit,
            "security_scan": self.security_scan,
            "overall_score": round(self.overall_score, 1),
            "approved_for_integration": self.approved_for_integration,
            "recommendations": self.recommendations,
        }


@dataclass
class UIIntegrationPlan:
    """Audited integration plan requiring explicit approval before project modification."""
    plan_id: str
    component_id: str
    library_id: str
    chosen_method: UIIntegrationMethod
    target_framework: str
    target_file_path: str
    packages_to_install: List[str]
    commands_to_review: List[str]
    adapted_source_code: str
    design_tokens_injected: Dict[str, str]
    security_cleared: bool
    license_cleared: bool
    plan_digest: str
    post_integration_checks: List[str]
    requires_approval: bool = True
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "component_id": self.component_id,
            "library_id": self.library_id,
            "chosen_method": self.chosen_method.value,
            "target_framework": self.target_framework,
            "target_file_path": self.target_file_path,
            "packages_to_install": self.packages_to_install,
            "commands_to_review": self.commands_to_review,
            "design_tokens_injected": self.design_tokens_injected,
            "security_cleared": self.security_cleared,
            "license_cleared": self.license_cleared,
            "plan_digest": self.plan_digest,
            "post_integration_checks": self.post_integration_checks,
            "requires_approval": self.requires_approval,
            "warnings": self.warnings,
            "adapted_source_preview": self.adapted_source_code[:400],
        }
