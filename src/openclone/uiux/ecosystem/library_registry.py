"""Centralized UI Library Registry managing external and internal UI ecosystems."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from openclone.uiux.ecosystem.models import (
    UIIntegrationMethod,
    UILibraryAvailability,
    UILibraryDescriptor,
    UILicenseType,
    UIVerifiedInterfaces,
)


class UILibraryRegistry:
    """Manages external UI component ecosystems with strictly verified interface flags."""

    def __init__(self):
        self._libraries: Dict[str, UILibraryDescriptor] = {}
        self._populate_canonical_libraries()

    def register(self, descriptor: UILibraryDescriptor) -> None:
        self._libraries[descriptor.library_id.lower()] = descriptor

    def get(self, library_id: str) -> Optional[UILibraryDescriptor]:
        return self._libraries.get(library_id.lower())

    def list_all(
        self,
        framework: Optional[str] = None,
        styling: Optional[str] = None,
        commercial_only: bool = False,
    ) -> List[UILibraryDescriptor]:
        libs = list(self._libraries.values())
        if framework:
            fw_lower = framework.lower()
            libs = [
                lib for lib in libs
                if any(fw_lower in f.lower() for f in lib.supported_frameworks)
            ]
        if styling:
            st_lower = styling.lower()
            libs = [
                lib for lib in libs
                if any(st_lower in s.lower() for s in lib.styling_technologies)
            ]
        if commercial_only:
            libs = [lib for lib in libs if lib.commercial_allowed]
        return sorted(libs, key=lambda l: l.library_id)

    def supports_method_verified(self, library_id: str, method: UIIntegrationMethod) -> bool:
        """Strictly verify whether an integration interface actually exists before invocation."""
        lib = self.get(library_id)
        if not lib or method not in lib.integration_methods:
            return False
        vi = lib.verified_interfaces
        check_map = {
            UIIntegrationMethod.PUBLIC_REST_API: vi.has_public_rest_api,
            UIIntegrationMethod.OFFICIAL_MCP: vi.has_official_mcp,
            UIIntegrationMethod.COMMUNITY_MCP: vi.has_community_mcp,
            UIIntegrationMethod.CLI_INSTALL: vi.has_cli,
            UIIntegrationMethod.NPM_PACKAGE: vi.has_npm_package,
            UIIntegrationMethod.SHADCN_REGISTRY: vi.has_shadcn_registry,
            UIIntegrationMethod.DIRECT_SOURCE_IMPORT: vi.has_direct_source,
        }
        return bool(check_map.get(method, False))

    def _populate_canonical_libraries(self) -> None:
        """Register verified profiles for Uilora, ForgeUI (.com), Uiverse, and Forge UI (.org)."""
        libraries = [
            UILibraryDescriptor(
                library_id="uilora",
                name="Uilora",
                source_url="https://www.uilora.com/",
                description=(
                    "Animation-first, interactive UI component collection (700+ animated components, "
                    "hero sections, dynamic backgrounds, cards, terminal pricing blocks) for React, Next.js, "
                    "and React Native."
                ),
                integration_methods=[
                    UIIntegrationMethod.OFFICIAL_MCP,
                    UIIntegrationMethod.CLI_INSTALL,
                    UIIntegrationMethod.DIRECT_SOURCE_IMPORT,
                ],
                verified_interfaces=UIVerifiedInterfaces(
                    has_public_rest_api=False,
                    has_official_mcp=True,
                    mcp_endpoint_or_command="Uilora MCP Server (IDE workspace config per uilora.com docs)",
                    has_community_mcp=False,
                    has_cli=True,
                    cli_command_template="npx uilora@latest add {component}",
                    has_npm_package=False,
                    has_shadcn_registry=False,
                    has_direct_source=True,
                    verification_notes=(
                        "Verified: uses copy-paste / CLI (npx uilora@latest add) and official MCP workflow. "
                        "No public unauthenticated REST API documented."
                    ),
                ),
                supported_frameworks=["react", "nextjs", "react-native"],
                styling_technologies=["tailwind", "css", "typescript"],
                component_categories=[
                    "animations",
                    "backgrounds",
                    "hero-sections",
                    "cards",
                    "pricing-blocks",
                    "navigation",
                    "interactions",
                ],
                dependencies=["tailwindcss", "framer-motion", "typescript"],
                license_type=UILicenseType.FREEMIUM_COMMERCIAL_OK,
                license_summary=(
                    "Commercial end-product use permitted on free & Pro tiers. Attribution required for "
                    "open-source tier; standalone redistribution or reselling as competing library prohibited."
                ),
                commercial_allowed=True,
                attribution_required=True,
                redistribution_restricted=True,
                auth_required=False,
                availability=UILibraryAvailability.FREEMIUM_GATED,
                pricing_model="freemium (free tier + paid pro.uilora.com subscription)",
                metadata={"pro_portal": "https://pro.uilora.com", "contact": "support@uilora.com"},
            ),
            UILibraryDescriptor(
                library_id="forgeui-com",
                name="ForgeUI",
                source_url="https://www.forgeui.com/",
                description=(
                    "Customized shadcn/ui component variants, copy-and-paste responsive website sections "
                    "(navbar, hero, feature grids, timelines, pricing, auth), and complete page templates."
                ),
                integration_methods=[
                    UIIntegrationMethod.DIRECT_SOURCE_IMPORT,
                ],
                verified_interfaces=UIVerifiedInterfaces(
                    has_public_rest_api=False,
                    has_official_mcp=False,
                    has_community_mcp=False,
                    has_cli=False,
                    has_npm_package=False,
                    has_shadcn_registry=False,
                    has_direct_source=True,
                    verification_notes=(
                        "Verified: developer preview & copy-paste library aligned with shadcn/ui & Tailwind CSS. "
                        "No verified public REST API or official MCP endpoint published on forgeui.com."
                    ),
                ),
                supported_frameworks=["react", "nextjs"],
                styling_technologies=["tailwind", "shadcn", "css", "typescript"],
                component_categories=[
                    "forms-inputs",
                    "navigation-layout",
                    "feedback-overlays",
                    "data-display",
                    "website-sections",
                    "templates",
                ],
                dependencies=["tailwindcss", "@radix-ui/react-slot", "class-variance-authority", "clsx"],
                license_type=UILicenseType.OPEN_SNIPPETS_PAID_TEMPLATES,
                license_summary=(
                    "Components and sections are free open snippets for personal/commercial projects; "
                    "full page templates require per-template commercial purchase (~$19). No raw resale."
                ),
                commercial_allowed=True,
                attribution_required=False,
                redistribution_restricted=True,
                auth_required=False,
                availability=UILibraryAvailability.FREEMIUM_GATED,
                pricing_model="free components/sections + paid templates",
                metadata={"ecosystem_pair": "forgeui-org"},
            ),
            UILibraryDescriptor(
                library_id="uiverse",
                name="Uiverse",
                source_url="https://uiverse.io/",
                description=(
                    "Community-driven open-source catalog (3,800+ elements) of micro-interactions, "
                    "buttons, cards, loaders, toggles, inputs, and CSS/Tailwind visual effects backed by "
                    "uiverse-io/galaxy."
                ),
                integration_methods=[
                    UIIntegrationMethod.COMMUNITY_MCP,
                    UIIntegrationMethod.DIRECT_SOURCE_IMPORT,
                ],
                verified_interfaces=UIVerifiedInterfaces(
                    has_public_rest_api=False,
                    has_official_mcp=False,
                    has_community_mcp=True,
                    community_mcp_command="npx -y uiverse-mcp",
                    has_cli=False,
                    has_npm_package=False,
                    has_shadcn_registry=False,
                    has_direct_source=True,
                    source_repo_url="https://github.com/uiverse-io/galaxy",
                    verification_notes=(
                        "Verified: No official hosted REST API or official MCP server. Community MCP bridge "
                        "(Fabi-SPL/uiverse-mcp) caches the open-source uiverse-io/galaxy GitHub repository."
                    ),
                ),
                supported_frameworks=["html", "css", "react", "nextjs", "vue", "svelte"],
                styling_technologies=["css", "tailwind"],
                component_categories=[
                    "buttons",
                    "cards",
                    "loaders",
                    "toggles",
                    "checkboxes",
                    "inputs",
                    "tooltips",
                    "micro-interactions",
                ],
                dependencies=[],
                license_type=UILicenseType.MIT,
                license_summary="MIT License across uiverse-io/galaxy elements; permissive commercial and personal use.",
                commercial_allowed=True,
                attribution_required=False,
                redistribution_restricted=False,
                auth_required=False,
                availability=UILibraryAvailability.PUBLIC_AVAILABLE,
                pricing_model="100% free open-source",
                metadata={
                    "galaxy_repo": "https://github.com/uiverse-io/galaxy",
                    "community_mcp_repo": "https://github.com/Fabi-SPL/uiverse-mcp",
                },
            ),
            UILibraryDescriptor(
                library_id="forgeui-org",
                name="Forge UI Ecosystem",
                source_url="https://www.forgeui.org/",
                description=(
                    "MIT-licensed React admin UI kit, page blocks, and AI agent toolkit targeting Next.js, "
                    "React, Tailwind CSS v4, with official HTTP MCP server and shadcn CLI registry blocks."
                ),
                integration_methods=[
                    UIIntegrationMethod.OFFICIAL_MCP,
                    UIIntegrationMethod.NPM_PACKAGE,
                    UIIntegrationMethod.SHADCN_REGISTRY,
                    UIIntegrationMethod.DIRECT_SOURCE_IMPORT,
                ],
                verified_interfaces=UIVerifiedInterfaces(
                    has_public_rest_api=False,
                    has_official_mcp=True,
                    mcp_endpoint_or_command="https://www.forgeui.org/api/mcp",
                    has_community_mcp=False,
                    has_cli=True,
                    cli_command_template="npx shadcn@latest add https://www.forgeui.org/r/{block}.json",
                    has_npm_package=True,
                    npm_package_name="@forge-ui-official/core",
                    has_shadcn_registry=True,
                    shadcn_registry_pattern="https://www.forgeui.org/r/{block}.json",
                    has_direct_source=True,
                    verification_notes=(
                        "Verified: exposes official HTTP MCP server (https://www.forgeui.org/api/mcp), "
                        "npm package @forge-ui-official/core, and shadcn registry JSON endpoints."
                    ),
                ),
                supported_frameworks=["react", "nextjs"],
                styling_technologies=["tailwind", "shadcn", "css", "typescript"],
                component_categories=[
                    "admin-blocks",
                    "dashboards",
                    "data-tables",
                    "agent-workspaces",
                    "navigation",
                    "forms",
                ],
                dependencies=["@forge-ui-official/core", "react", "tailwindcss"],
                license_type=UILicenseType.MIT,
                license_summary="MIT License; free to modify and integrate into personal and commercial production apps.",
                commercial_allowed=True,
                attribution_required=False,
                redistribution_restricted=False,
                auth_required=False,
                availability=UILibraryAvailability.PUBLIC_AVAILABLE,
                pricing_model="free MIT open-source",
                metadata={"setup_script_url": "https://www.forgeui.org/setup.sh", "requires_script_inspection": True},
            ),
        ]
        for lib in libraries:
            self.register(lib)
