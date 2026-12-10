"""
OpenClone UI/UX - Tier-1 Premium Design System & Anti-Slop Tokens.

Extends Taste Skill v2.6.0 with x.ai, figma.com, and linear.app caliber micro-interactions,
tactile spring physics, deep obsidian palettes, and mandatory 15 UI state CSS primitives.
"""

from typing import Dict
from src.openclone.uiux.tokens import export_premium_css

PREMIUM_CSS_TOKENS = export_premium_css()


class PremiumDesignTokenRegistry:
    """Provides tier-1 design tokens generated from tokens.py (single source of truth)."""

    @staticmethod
    def get_premium_css() -> str:
        return export_premium_css()

    @staticmethod
    def get_banned_anti_patterns() -> Dict[str, str]:
        return {
            "purple_gradient": "Multi-color purple-to-pink background gradients are strictly banned.",
            "uncontained_blur": "Floating blurry neon glow circles are strictly banned.",
            "low_contrast_text": "Text must maintain at least 4.5:1 WCAG AA contrast ratio.",
            "missing_skeleton": "All asynchronous views must implement layout-matching skeleton shimmers.",
            "unresponsive_touch": "All clickable targets must have at least 44x44px hitbox dimensions.",
        }
