"""UI Preview Engine generating structured previews, source references, and side-by-side comparisons."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from openclone.uiux.tokens import CANONICAL_UI_STATES
from openclone.uiux.ecosystem.analyzer import UIAnalysisEngine
from openclone.uiux.ecosystem.discovery import UIDiscoveryEngine
from openclone.uiux.ecosystem.library_registry import UILibraryRegistry


class UIPreviewEngine:
    """Provides sanitized previews, upstream source references, and side-by-side component comparisons."""

    def __init__(self, registry: UILibraryRegistry, discovery: UIDiscoveryEngine, analyzer: UIAnalysisEngine):
        self.registry = registry
        self.discovery = discovery
        self.analyzer = analyzer

    @staticmethod
    def _sanitize_preview_html(markup: str) -> str:
        """Strip executable <script> tags or inline on* handlers from preview markup."""
        cleaned = re.sub(r"<script\b[^>]*>.*?</script>", "", markup, flags=re.IGNORECASE | re.DOTALL)
        cleaned = re.sub(r"\son[a-z]+\s*=\s*(['\"]).*?\1", "", cleaned, flags=re.IGNORECASE | re.DOTALL)
        return cleaned

    def generate_preview(self, component_id: str, target_framework: str = "react") -> Dict[str, Any]:
        """Build a preview payload with source references, interaction states, and analysis metrics."""
        entry = self.discovery.get(component_id)
        if not entry:
            raise ValueError(f"Unknown UI component ID: '{component_id}'")

        lib = self.registry.get(entry.library_id)
        analysis = self.analyzer.analyze_component(entry, target_framework=target_framework)

        return {
            "component_id": entry.component_id,
            "name": entry.name,
            "library": {
                "id": entry.library_id,
                "name": lib.name if lib else entry.library_id,
                "source_url": lib.source_url if lib else entry.source_url,
                "license": lib.license_type.value if lib else entry.license_tier,
            },
            "entry_kind": entry.entry_kind.value,
            "category": entry.category,
            "description": entry.description,
            "preview_supported": entry.preview_supported,
            "sanitized_preview_markup": self._sanitize_preview_html(entry.preview_markup),
            "preview_styles": entry.preview_styles,
            "source_reference": {
                "upstream_url": entry.source_url,
                "cli_target": entry.cli_target,
                "registry_url": entry.registry_url,
            },
            "responsive_breakpoints": entry.responsive_breakpoints,
            "accessibility_features": entry.accessibility_features,
            "recommended_operational_states": [s.value for s in list(CANONICAL_UI_STATES.keys())[:8]],
            "analysis_summary": {
                "overall_score": round(analysis.overall_score, 1),
                "anti_slop_passed": analysis.anti_slop_passed,
                "approved_for_integration": analysis.approved_for_integration,
                "license_cleared": analysis.license_audit["cleared_for_app_use"],
            },
        }

    def compare_components(
        self,
        component_ids: List[str],
        target_framework: str = "react",
        commercial_project: bool = True,
    ) -> Dict[str, Any]:
        """Produce a structured side-by-side comparison across quality, compatibility, deps, and license."""
        if not component_ids:
            raise ValueError("Provide at least one component_id to compare.")

        rows: List[Dict[str, Any]] = []
        for cid in component_ids:
            entry = self.discovery.get(cid)
            if not entry:
                raise ValueError(f"Unknown UI component ID in comparison: '{cid}'")
            report = self.analyzer.analyze_component(
                entry,
                target_framework=target_framework,
                commercial_project=commercial_project,
            )
            lib = self.registry.get(entry.library_id)
            rows.append({
                "component_id": entry.component_id,
                "name": entry.name,
                "library_id": entry.library_id,
                "license": lib.license_type.value if lib else entry.license_tier,
                "commercial_cleared": report.license_audit["cleared_for_app_use"],
                "overall_score": round(report.overall_score, 1),
                "visual_quality_score": round(report.visual_quality_score, 1),
                "accessibility_score": round(report.accessibility_score, 1),
                "performance_score": round(report.performance_score, 1),
                "estimated_bundle_kb": entry.estimated_bundle_kb,
                "dependencies": entry.dependencies,
                "framework_compatible": report.framework_compatibility["compatible"],
                "source_url": entry.source_url,
            })

        rows.sort(key=lambda r: (-int(r["commercial_cleared"]), -r["overall_score"], r["estimated_bundle_kb"]))
        return {
            "target_framework": target_framework,
            "compared_count": len(rows),
            "recommended_winner": rows[0]["component_id"],
            "comparison_matrix": rows,
        }
