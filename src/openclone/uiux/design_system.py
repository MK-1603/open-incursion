"""Universal Design Engineering System uniting Tokens, Color, Floorplans, Components, Checklists & QA."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.blueprint.orchestrator import UniversalProductBlueprintOrchestrator
from src.openclone.uiux.auditors import run_audited_uiux_build_pipeline
from src.openclone.uiux.checklist import ProjectChecklistGenerator
from src.openclone.uiux.color_intelligence import ColorIntelligenceSystem


DEMO_THEMES: Dict[str, Dict[str, str]] = {
    "obsidian": {
        "bg_canvas": "#09090b",
        "bg_surface": "#111114",
        "text_primary": "#fafafa",
        "text_secondary": "#a1a1aa",
        "accent": "#fafafa",
        "accent_ink": "#09090b",
        "border_hairline": "#27272a",
    },
    "editorial-light": {
        "bg_canvas": "#fafafa",
        "bg_surface": "#ffffff",
        "text_primary": "#09090b",
        "text_secondary": "#52525b",
        "accent": "#09090b",
        "accent_ink": "#fafafa",
        "border_hairline": "#e4e4e7",
    },
    "swiss-minimal": {
        "bg_canvas": "#f8f7f4",
        "bg_surface": "#ffffff",
        "text_primary": "#141413",
        "text_secondary": "#57544e",
        "accent": "#141413",
        "accent_ink": "#f8f7f4",
        "border_hairline": "#dedad2",
    },
}


class UniversalDesignEngineeringSystem:
    """Centralized coordinator for Design Foundations, Color, Floorplans, Components & Design QA."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()

    def audit_all_themes(self) -> Dict[str, Any]:
        results = {}
        for name, palette in DEMO_THEMES.items():
            results[name] = ColorIntelligenceSystem.build_three_tier_tokens(name, palette)
        return {
            "themes_checked": len(results),
            "all_wcag_aa_compliant": all(r["wcag_aa_compliant"] for r in results.values()),
            "themes": results,
        }

    def generate_application_floorplan(self, project_name: str, prompt: str, category: str = "SaaS Application") -> Dict[str, Any]:
        return UniversalProductBlueprintOrchestrator.generate_product_blueprint(
            project_name=project_name,
            prompt=prompt,
            category=category,
        )

    def run_design_qa(self, demo_dir: Optional[Path] = None) -> Dict[str, Any]:
        target_dir = demo_dir or (self.workspace_root / "examples" / "openclone-uiux-demo")
        theme_audit = self.audit_all_themes()
        skills_integ = ProjectChecklistGenerator.integrate_skills(self.workspace_root)
        required_files = ["styles.css", "landing.html", "public-site.html", "dashboard.html", "CHECKLIST.md"]
        missing_files = [f for f in required_files if not (target_dir / f).exists()]

        css_text = (target_dir / "styles.css").read_text(encoding="utf-8") if (target_dir / "styles.css").exists() else ""
        html_text = (target_dir / "landing.html").read_text(encoding="utf-8") if (target_dir / "landing.html").exists() else ""
        css_color_audit = ColorIntelligenceSystem.audit_css_colors(css_text)
        audited_pipeline = run_audited_uiux_build_pipeline(
            prompt="Build responsive landing page and dashboard with interactive transitions",
            css_text=css_text,
            html_text=html_text,
            workspace_root=self.workspace_root,
        )
        has_reduced_motion = "prefers-reduced-motion" in css_text
        has_tabular_nums = "tabular-nums" in css_text
        has_focus_visible = ":focus-visible" in css_text
        has_morphisms = all(m in css_text for m in ("obsidian", "neumorphism", "brutalism", "swiss", "glass"))

        passed = (
            theme_audit["all_wcag_aa_compliant"]
            and css_color_audit["passed"]
            and audited_pipeline["passed"]
            and len(missing_files) == 0
            and has_reduced_motion
            and has_tabular_nums
            and has_focus_visible
            and has_morphisms
        )
        return {
            "passed": passed,
            "themes_wcag_aa": theme_audit["all_wcag_aa_compliant"],
            "css_color_audit": css_color_audit,
            "audited_pipeline": audited_pipeline,
            "skills_integrated": skills_integ["skills_present_on_disk"],
            "missing_files": missing_files,
            "checks": {
                "prefers_reduced_motion": has_reduced_motion,
                "tabular_nums": has_tabular_nums,
                "focus_visible": has_focus_visible,
                "user_choice_morphisms": has_morphisms,
            },
        }
