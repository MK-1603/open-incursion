"""OpenClone Structural Wireframe & Spatial Floorplan Generation Engine.

Generates structured, mathematical layout wireframes and spatial floorplans
for every page in the inventory, detailing 12-column grid tracks, symmetric
left/right gutters, z-index layering, responsive 390/768/1440px matrices,
and ASCII structural blueprints.
"""
from __future__ import annotations

from typing import Any, Dict, List
from src.openclone.blueprint.models import PageDefinition, LayoutType


class WireframeEngine:
    """Produces structural wireframe specifications and spatial layout floorplans."""

    @classmethod
    def _build_blocks(cls, page: PageDefinition) -> List[Dict[str, Any]]:
        if page.layout == LayoutType.LANDING:
            return [
                {"section": "Header", "type": "navigation_bar", "height_px": 72, "col_span": "1 / 13", "items": ["Logo", "Navigation Links", "Sign In CTA"]},
                {"section": "Hero", "type": "hero_content", "height_px": 560, "col_span": "1 / 13", "items": ["Headline", "Subhead", "Primary Action Button", "Interactive 3D / Visual Stage"]},
                {"section": "Features", "type": "3_column_grid", "height_px": 360, "col_span": "1 / 13", "items": ["Feature Cards (1..3)", "Icons", "Explanatory Copy"]},
                {"section": "Footer", "type": "global_footer", "height_px": 120, "col_span": "1 / 13", "items": ["Copyright", "Legal Links", "Social Icons"]},
            ]
        elif page.layout == LayoutType.SIDEBAR_WORKSPACE:
            return [
                {"section": "TopNav", "type": "utility_bar", "height_px": 56, "col_span": "1 / 13", "items": ["Search Bar", "Notification Bell", "User Profile Menu"]},
                {"section": "Sidebar", "type": "vertical_navigation", "width_px": 240, "col_span": "1 / 3", "items": ["Brand Logo", "Dashboard", "Core Features", "Settings", "Admin"]},
                {"section": "MainContent", "type": "workspace_body", "height_px": 800, "col_span": "3 / 13", "items": ["Page Header & Breadcrumbs", "Filter Toolbar", "Primary Data Table / Chart", "Pagination"]},
            ]
        elif page.layout == LayoutType.AUTH_CARD:
            return [
                {"section": "CenteringCanvas", "type": "auth_wrapper", "width_px": 440, "col_span": "4 / 10", "items": ["Brand Logo", "Title", "Input Fields (Email, Password)", "Submit Button", "OAuth Divider"]},
            ]
        else:
            return [
                {"section": "Header", "type": "standard_header", "height_px": 64, "col_span": "1 / 13", "items": ["Breadcrumbs", "Action Buttons"]},
                {"section": "ContentGrid", "type": "2_column_form", "height_px": 600, "col_span": "1 / 13", "items": ["Input Form Groups", "Save / Cancel Actions"]},
            ]

    @classmethod
    def _build_ascii_floorplan(cls, page: PageDefinition, blocks: List[Dict[str, Any]]) -> str:
        """Builds an edge-aligned ASCII spatial floorplan for pre-build verification."""
        width = 66
        border = "+" + "-" * (width - 2) + "+"
        lines = [
            f"SPATIAL FLOORPLAN [{page.title} :: {page.layout.value}]",
            "Gutter Policy: w-full | padding-inline: clamp(16px, 3vw, 48px) | Zero Dead Side Gaps",
            border,
        ]
        if page.layout == LayoutType.SIDEBAR_WORKSPACE:
            lines.append(f"| {'TopNav (col 1..13, h=56px, full-bleed)':<{width - 4}} |")
            lines.append(border)
            lines.append(f"| {'Sidebar (240px)':<19} | {'MainContent (col 3..13, flex-1)':<{width - 26}} |")
            lines.append(f"| {'Nav / Workspaces':<19} | {'Header -> FilterBar -> DataGrid':<{width - 26}} |")
            lines.append(border)
        else:
            for block in blocks:
                label = f"{block['section']} ({block['type']}, {block.get('col_span', '1 / 13')})"
                lines.append(f"| {label:<{width - 4}} |")
                lines.append(border)
        return "\n".join(lines)

    @classmethod
    def generate_spatial_floorplan(cls, page: PageDefinition) -> Dict[str, Any]:
        """Generates a full spatial alignment and responsive floorplan blueprint."""
        blocks = cls._build_blocks(page)
        breakpoints = {
            "390px_mobile": {
                "columns": 4,
                "gutter_px": 16,
                "inline_padding": "16px",
                "stacking": "vertical_single_column",
                "navigation": "bottom_sheet_or_drawer",
            },
            "768px_tablet": {
                "columns": 8,
                "gutter_px": 20,
                "inline_padding": "24px",
                "stacking": "2_column_modular_grid",
                "navigation": "collapsible_rail_or_top_bar",
            },
            "1440px_desktop": {
                "columns": 12,
                "gutter_px": 24,
                "inline_padding": "clamp(24px, 3vw, 48px)",
                "stacking": "full_bleed_symmetric_12col",
                "navigation": "persistent_top_or_240px_sidebar",
            },
        }
        alignment_rules = [
            "w-full root container with symmetric padding-inline (equal left & right edges)",
            "Zero narrow boxed max-w-5xl wrappers leaving dead left/right screen gaps",
            "12-column CSS Grid / subgrid baseline alignment across adjacent cards and forms",
            "Minimum 44x44px interactive touch targets with >=8px spacing separation",
        ]
        return {
            "page_id": page.page_id,
            "layout_type": page.layout.value,
            "grid_system": "12-column symmetric baseline grid",
            "edge_symmetry_contract": {
                "full_width": True,
                "symmetric_padding_inline": "clamp(16px, 3vw, 48px)",
                "dead_side_gaps_allowed": False,
            },
            "zones": blocks,
            "breakpoints": breakpoints,
            "alignment_rules": alignment_rules,
            "ascii_floorplan": cls._build_ascii_floorplan(page, blocks),
        }

    @classmethod
    def generate_wireframe_for_page(cls, page: PageDefinition) -> Dict[str, Any]:
        """Generates layout wireframe and spatial floorplan blueprint for a given page."""
        blocks = cls._build_blocks(page)
        spatial_floorplan = cls.generate_spatial_floorplan(page)

        return {
            "page_id": page.page_id,
            "title": page.title,
            "slug": page.slug,
            "layout_type": page.layout.value,
            "wireframe_blocks": blocks,
            "required_components": page.required_components,
            "spatial_floorplan": spatial_floorplan,
        }
