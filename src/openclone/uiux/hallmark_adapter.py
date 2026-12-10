"""Hallmark Frontend Engineering Adapter for OpenClone.

Generates high-craft, deliberate frontend interfaces rejecting generic AI landing pages,
repetitive card templates, and meaningless gradients.
Repository: https://github.com/Nutlope/hallmark
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import re


@dataclass
class HallmarkComponentSpec:
    """Specification of a high-craft frontend component."""
    component_name: str
    archetype: str  # e.g., "bento", "minimal_saas", "editorial_commerce", "dense_analytics"
    primary_purpose: str
    anti_slop_constraints: List[str]
    spacing_scale: str = "4px/8px deterministic"
    typography_contrast: str = "Inter / Geist / JetBrains Mono"
    motion_token: str = "cubic-bezier(0.16, 1, 0.3, 1)"


class HallmarkFrontendEngine:
    """Enforces distinctive, product-specific frontend architecture without AI slop."""

    BANNED_AI_SLOP_TOKENS = [
        "bg-gradient-to-r from-purple-500 to-indigo-600",
        "backdrop-blur-md bg-white/10 border-white/20",  # overused generic glassmorphism
        "rounded-3xl shadow-2xl p-8 hover:scale-105 transition-transform",  # generic card
        "Unlock the power of Next-Gen AI",  # generic placeholder copy
        "Start your journey today",
    ]

    LEFT_RIGHT_GAP_PATTERN = re.compile(
        r"(?:mx-auto\s+max-w-(?:xs|sm|md|lg|xl|2xl|3xl|4xl|5xl)\b|max-w-(?:xs|sm|md|lg|xl|2xl|3xl|4xl|5xl)\s+mx-auto\b)"
    )

    def validate_markup(self, markup: str) -> Dict[str, Any]:
        """Audit markup against hallmark anti-slop and edge-to-edge symmetry rules."""
        violations = []
        for token in self.BANNED_AI_SLOP_TOKENS:
            if token.lower() in markup.lower():
                violations.append(f"AI Slop detected: '{token}'")

        if self.LEFT_RIGHT_GAP_PATTERN.search(markup):
            violations.append(
                "Dead left/right gap wrapper detected (narrow mx-auto max-w-* box): use w-full with symmetric inline padding (px-4 sm:px-6 lg:px-8)."
            )

        # Check for asymmetric Tailwind padding/margin (e.g. pl-6 without pr-* or px-*)
        has_pl = bool(re.search(r"\bpl-\d+\b", markup))
        has_pr = bool(re.search(r"\bpr-\d+\b", markup))
        if has_pl != has_pr and not re.search(r"\bpx-\d+\b", markup):
            violations.append("Asymmetric left/right inline padding detected; align equal left and right edges with px-*.")

        # Check for meaningful semantic elements
        has_main = "<main" in markup
        has_nav = "<nav" in markup or "<header" in markup
        has_buttons = "<button" in markup or "role=\"button\"" in markup

        craft_score = 1.0 - (len(violations) * 0.25)
        craft_score = max(0.0, min(1.0, craft_score))

        return {
            "craft_score": craft_score,
            "passed": craft_score >= 0.75 and len(violations) == 0,
            "violations": violations,
            "semantic_structure": {
                "has_main": has_main,
                "has_nav": has_nav,
                "has_interactive_elements": has_buttons,
            },
            "recommendation": "Use full-width edge-aligned containers (w-full px-4 sm:px-6 lg:px-8), deliberate typography hierarchy, and 1px border contrasts.",
        }

    def generate_component_boilerplate(self, spec: HallmarkComponentSpec) -> str:
        """Generate high-craft edge-aligned Tailwind/React component conforming to hallmark rules."""
        return f"""// Hallmark High-Craft Component: {spec.component_name}
// Archetype: {spec.archetype} | Motion: {spec.motion_token}
import React from 'react';

export interface {spec.component_name}Props {{
  className?: string;
  children?: React.ReactNode;
}}

export const {spec.component_name}: React.FC<{spec.component_name}Props> = ({{
  className = '',
  children,
}}) => {{
  return (
    <section className={{`relative w-full overflow-hidden border border-zinc-800 bg-zinc-950 px-4 py-6 sm:px-6 lg:px-8 text-zinc-100 transition-colors duration-200 ${{className}}`}}>
      <div className="flex w-full flex-col gap-4">
        <header className="flex items-center justify-between border-b border-zinc-800/80 pb-4">
          <h3 className="font-mono text-xs uppercase tracking-wider text-zinc-400">
            {spec.primary_purpose}
          </h3>
        </header>
        <div className="mt-2 text-sm leading-relaxed text-zinc-300">
          {{children}}
        </div>
      </div>
    </section>
  );
}};
export default {spec.component_name};
"""
