"""3D, Motion, Scroll, Visual Filter & Interactive Web Engineering Engine."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

from src.openclone.motion.tokens import (
    ANIMATION_PRESETS,
    DURATION_TOKENS,
    EASING_TOKENS,
    SPRING_CONFIGS,
    export_motion_css,
)


@dataclass
class ThreeDTechRecommendation:
    recommended_stack: str
    reason: str
    use_webgl_engine: bool
    lazy_load_required: bool
    polygon_budget: int
    mobile_fallback: str
    cleanup_requirements: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class MotionEngineeringSystem:
    """Centralized engineering engine for 3D, Motion, Scroll, Filters, Filtering & Motion QA."""

    @staticmethod
    def recommend_3d_technology(experience_type: str, mobile_target: bool = True) -> ThreeDTechRecommendation:
        """Select the smallest appropriate 3D technology (never use WebGL for simple CSS depth)."""
        t = experience_type.lower()
        if any(k in t for k in ("card", "tilt", "flip", "parallax", "depth", "css")):
            return ThreeDTechRecommendation(
                recommended_stack="CSS 3D Transforms (perspective + preserve-3d)",
                reason="Lightweight hardware-composited CSS 3D avoids heavy WebGL bundle overhead.",
                use_webgl_engine=False,
                lazy_load_required=False,
                polygon_budget=0,
                mobile_fallback="Disable pointer tilt on touch devices; keep tap-to-flip.",
                cleanup_requirements=["Remove pointer listeners on unmount"],
            )
        if any(k in t for k in ("react", "configurator", "r3f")):
            return ThreeDTechRecommendation(
                recommended_stack="Three.js + React Three Fiber + Drei",
                reason="Declarative React scene graph for interactive 3D models & configurators.",
                use_webgl_engine=True,
                lazy_load_required=True,
                polygon_budget=50_000 if mobile_target else 150_000,
                mobile_fallback="Reduce DPR to 1.0, lower shadow map, or swap to static poster.",
                cleanup_requirements=["Dispose geometries, materials, textures & cancelAnimationFrame"],
            )
        return ThreeDTechRecommendation(
            recommended_stack="Three.js / WebGL (or Canvas2D/Video stream for lightweight terrain)",
            reason="Direct WebGL / Canvas control with strict lazy loading and resource disposal.",
            use_webgl_engine=True,
            lazy_load_required=True,
            polygon_budget=40_000 if mobile_target else 120_000,
            mobile_fallback="Pause offscreen frames via IntersectionObserver & cap FPS at 30.",
            cleanup_requirements=["Call renderer.dispose() & cancelAnimationFrame on teardown"],
        )

    @staticmethod
    def get_scroll_engineering_spec() -> Dict[str, Any]:
        """Centralized smooth scrolling, direction detection, parallax & scrollytelling spec."""
        return {
            "smooth_scrolling": {
                "native_css": "scroll-behavior: smooth",
                "optional_library": "Lenis (only when inertia/scrollytelling timelines require it)",
                "anchor_navigation_preserved": True,
                "reduced_motion_override": "scroll-behavior: auto",
            },
            "direction_detection": {
                "states": ["UP", "DOWN", "STOPPED", "STARTED"],
                "metrics": ["scrollY", "velocity", "progress_0_to_1"],
                "direction_rules": {
                    "DOWN": "Subtly compact header without hiding essential navigation",
                    "UP": "Restore full navigation visibility immediately",
                },
            },
            "parallax_and_scrollytelling": {
                "supported_layers": ["background", "image", "text", "3d", "mouse", "scroll_position"],
                "mobile_fallback": "Disable multi-layer parallax & long pinned sections on <= 768px",
                "viewport_observer": "IntersectionObserver with threshold >= 0.1",
            },
        }

    @staticmethod
    def get_visual_filters_and_transitions() -> Dict[str, Any]:
        """Reusable visual filter presets & route/modal/tab transition rules."""
        return {
            "visual_filters": [
                "progressive_blur",
                "grayscale_to_color",
                "opacity_fade",
                "clip_path_reveal",
                "frosted_glass_justified",
            ],
            "page_transitions": {
                "supported": ["route_enter", "route_exit", "modal_open", "modal_close", "tab_switch", "shared_element"],
                "max_duration_ms": DURATION_TOKENS["normal"],
                "conflict_guard": "Cancel or supersede in-flight transitions on rapid navigation",
            },
        }

    @staticmethod
    def filter_content_items(
        items: List[Dict[str, Any]],
        category: Optional[str] = None,
        query: Optional[str] = None,
        sort_by: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Real data-backed interactive content filtering (never decorative fake filtering)."""
        filtered = list(items)
        if category and category.lower() != "all":
            cat_l = category.lower()
            filtered = [it for it in filtered if str(it.get("category", "")).lower() == cat_l]
        if query and query.strip():
            q = query.strip().lower()
            filtered = [
                it for it in filtered
                if q in str(it.get("title", "")).lower()
                or q in str(it.get("description", "")).lower()
                or q in str(it.get("category", "")).lower()
            ]
        if sort_by and filtered and sort_by in filtered[0]:
            filtered.sort(key=lambda x: x[sort_by])

        return {
            "total": len(filtered),
            "empty": len(filtered) == 0,
            "items": filtered,
        }

    @staticmethod
    def get_responsive_motion_policy() -> Dict[str, Dict[str, Any]]:
        return {
            "desktop": {
                "pointer_3d_tilt": True,
                "magnetic_buttons": True,
                "max_simultaneous_animations": 6,
                "target_fps": 60,
            },
            "mobile": {
                "pointer_3d_tilt": False,
                "magnetic_buttons": False,
                "touch_first_tap_flip": True,
                "reduced_particles": True,
                "scroll_hijacking_allowed": False,
            },
        }

    @classmethod
    def run_motion_qa(cls, css_text: str, html_text: str) -> Dict[str, Any]:
        """Motion QA validation checking tokens, compositor properties, reduced-motion & cleanup."""
        issues: List[str] = []
        checks: List[str] = []

        if "prefers-reduced-motion" in css_text:
            checks.append("prefers_reduced_motion_supported")
        else:
            issues.append("Missing @media (prefers-reduced-motion: reduce)")

        if "IntersectionObserver" in html_text or "scroll-reveal" in css_text:
            checks.append("intersection_observer_scroll_reveal")
        else:
            issues.append("Missing IntersectionObserver scroll-triggered reveal")

        if any(k in css_text for k in ("perspective:", "preserve-3d", "rotateY(", "rotateX(")):
            checks.append("gpu_3d_transforms_used")
        else:
            issues.append("No 3D transforms detected")

        # Check for layout-thrashing animation properties inside @keyframes
        if "@keyframes" in css_text:
            import re
            for kf in re.findall(r"@keyframes[^{]+\{(.*?)\}\s*\}", css_text, flags=re.S):
                if re.search(r"\b(?:width|height|top|left|margin)\s*:", kf):
                    issues.append("Layout-thrashing property animated inside @keyframes")
            checks.append("compositor_safe_keyframes")

        return {
            "passed": len(issues) == 0,
            "presets_available": len(ANIMATION_PRESETS),
            "checks": checks,
            "issues": issues,
        }
