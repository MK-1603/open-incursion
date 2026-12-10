"""Modern Design Pattern Registry for OpenClone.

Maintains canonical definitions, appropriate use cases, advantages, limitations,
and implementation guidance for 14 modern UI/UX design patterns.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class PatternCategory(str, Enum):
    LAYOUT = "layout"
    DATA_DENSITY = "data-density"
    NAVIGATION = "navigation"
    FEEDBACK_LOADING = "feedback-and-loading"
    INTERACTION = "interaction"


@dataclass
class ModernDesignPattern:
    """Canonical specification for a modern design pattern."""
    pattern_id: str
    name: str
    category: PatternCategory
    description: str
    appropriate_use_cases: List[str]
    advantages: List[str]
    limitations: List[str]
    accessibility_considerations: List[str]
    implementation_guidance: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "name": self.name,
            "category": self.category.value,
            "description": self.description,
            "use_cases": self.appropriate_use_cases,
            "advantages": self.advantages,
            "limitations": self.limitations,
            "accessibility": self.accessibility_considerations,
            "implementation": self.implementation_guidance,
        }


CANONICAL_DESIGN_PATTERNS: Dict[str, ModernDesignPattern] = {
    "PAT-01": ModernDesignPattern(
        pattern_id="PAT-01",
        name="Minimalist Swiss Design",
        category=PatternCategory.LAYOUT,
        description="High-contrast typography, mathematical grid alignments, zero gratuitous decoration, and clear information hierarchy.",
        appropriate_use_cases=["Developer tools", "Analytics platforms", "Technical documentation", "Financial ledgers"],
        advantages=["Maximum readability", "Zero cognitive visual fatigue", "Ultra-fast rendering performance"],
        limitations=["Can feel stark or sterile if typography scale is poorly tuned"],
        accessibility_considerations=["Exceeds WCAG 2.2 contrast by default (> 14:1 ratio)"],
        implementation_guidance="Use neutral canvas (#050506), clean border hairlines, and strict 8-point spatial rhythm.",
    ),
    "PAT-02": ModernDesignPattern(
        pattern_id="PAT-02",
        name="Bento Grid",
        category=PatternCategory.LAYOUT,
        description="Modular compartment layout with variable column/row spans (1x1, 2x1, 2x2) communicating feature hierarchy.",
        appropriate_use_cases=["Product feature overviews", "Executive dashboard summaries", "Portfolio showcases"],
        advantages=["Visually dynamic", "Prioritizes high-value metrics over repetitive lists", "Naturally responsive"],
        limitations=["Unsuitable for deep linear lists or homogeneous catalogs"],
        accessibility_considerations=["DOM tab-order must follow visual reading order (top-to-bottom, left-to-right)"],
        implementation_guidance="CSS Grid with auto-fit / auto-fill, `gap-4`, and surface layer 2 elevation cards.",
    ),
    "PAT-03": ModernDesignPattern(
        pattern_id="PAT-03",
        name="Data-Dense Interface",
        category=PatternCategory.DATA_DENSITY,
        description="High information density view maximizing visible data points without introducing visual chaos.",
        appropriate_use_cases=["Compliance audit logs", "Network monitoring", "Stock trading desks", "DevOps consoles"],
        advantages=["Reduces scrolling", "Allows instant cross-row comparison", "Preferred by technical power users"],
        limitations=["Intimidating for casual or first-time consumers"],
        accessibility_considerations=["Must provide row hover highlights, sticky headers, and tabular-nums"],
        implementation_guidance="Compact 32px/36px row heights, monospaced numeric columns, and sticky filter rails.",
    ),
    "PAT-04": ModernDesignPattern(
        pattern_id="PAT-04",
        name="Command Palette (Cmd+K)",
        category=PatternCategory.NAVIGATION,
        description="Keyboard-first floating command search and shortcut execution hub.",
        appropriate_use_cases=["Complex SaaS applications", "Code editors", "Project management platforms"],
        advantages=["10x faster navigation for power users", "Eliminates deep multi-level menu hunting"],
        limitations=["Hidden affordance for users who only rely on touch or mouse clicks"],
        accessibility_considerations=["Focus must be trapped inside input; Esc key dismisses; screen reader announces active item"],
        implementation_guidance="Use native `<dialog>` or accessible combobox, global keyboard listener, and spring entrance.",
    ),
    "PAT-05": ModernDesignPattern(
        pattern_id="PAT-05",
        name="Progressive Disclosure",
        category=PatternCategory.INTERACTION,
        description="Presenting essential information upfront while deferring advanced settings or details behind secondary interactions.",
        appropriate_use_cases=["Complex form configurations", "Analytical drills", "Advanced settings panels"],
        advantages=["Minimizes initial cognitive load", "Keeps screens uncluttered for 80% of routine workflows"],
        limitations=["Can hide critical actions if primary vs secondary threshold is misjudged"],
        accessibility_considerations=["Use accessible `<details>/<summary>` or `aria-expanded` toggles"],
        implementation_guidance="Use expandable drawer panels, inline accordions, or flyout side sheets.",
    ),
    "PAT-06": ModernDesignPattern(
        pattern_id="PAT-06",
        name="Skeleton Screen Loading",
        category=PatternCategory.FEEDBACK_LOADING,
        description="Shimmering content-shaped placeholders displayed while asynchronous data fetches.",
        appropriate_use_cases=["Dynamic data feeds", "Analytics dashboards", "User profile pages"],
        advantages=["Maintains layout stability (zero CLS)", "Reduces perceived waiting time"],
        limitations=["Must match the exact bounding box of the incoming content"],
        accessibility_considerations=["Declare `aria-busy='true'` on loading container; announce completion via live region"],
        implementation_guidance="Animated GPU gradient shimmer mask running strictly on opacity / transform compositor.",
    ),
    "PAT-07": ModernDesignPattern(
        pattern_id="PAT-07",
        name="Split Master-Detail Layout",
        category=PatternCategory.LAYOUT,
        description="Persistent left rail list with detailed right view pane.",
        appropriate_use_cases=["Email clients", "Issue trackers", "Chat logs", "Audit log inspector"],
        advantages=["Enables rapid sequential item browsing without route switching"],
        limitations=["Requires responsive collapse into full-screen view on mobile (< 768px)"],
        accessibility_considerations=["Keyboard arrow navigation between list items must sync detail view without tab loss"],
        implementation_guidance="Flexbox with `w-80 border-r` master rail and `flex-1 overflow-y-auto` detail pane.",
    ),
    "PAT-08": ModernDesignPattern(
        pattern_id="PAT-08",
        name="Inline Editing",
        category=PatternCategory.INTERACTION,
        description="Click-to-edit values directly on display surfaces without opening separate edit modals.",
        appropriate_use_cases=["Kanban cards", "Spreadsheet cells", "Quick setting toggles"],
        advantages=["Frictionless updates; maintains spatial context"],
        limitations=["Can cause accidental mutations if enter/escape confirmations are absent"],
        accessibility_considerations=["Must support Enter to commit and Esc to cancel with explicit screen reader status"],
        implementation_guidance="Swap span to input on click; commit on blur or Enter; revert on Esc.",
    ),
    "PAT-09": ModernDesignPattern(
        pattern_id="PAT-09",
        name="Contextual Floating Action Bar",
        category=PatternCategory.INTERACTION,
        description="Bottom-anchored action pill appearing when items are multi-selected.",
        appropriate_use_cases=["Bulk table actions", "Multi-file management", "Batch approval flows"],
        advantages=["Keeps bulk triggers close to pointer/thumb without cluttering fixed topbars"],
        limitations=["Can obscure bottom-most table row if not padded"],
        accessibility_considerations=["Focus should remain in table or shift gracefully to action bar"],
        implementation_guidance="Fixed bottom-6 centered pill with spring entrance, count badge, and batch triggers.",
    ),
    "PAT-10": ModernDesignPattern(
        pattern_id="PAT-10",
        name="Editorial Long-Form Layout",
        category=PatternCategory.LAYOUT,
        description="Generous typography, optimal reading measure (65-75ch), and serene vertical pacing.",
        appropriate_use_cases=["Blog articles", "Release notes", "Technical case studies"],
        advantages=["Optimal reading comprehension and zero distraction"],
        limitations=["Unsuitable for analytical data entry dashboards"],
        accessibility_considerations=["Strict line-length limit to prevent eye tracking fatigue across wide monitors"],
        implementation_guidance="`max-w-prose` (65ch) centered with Major Third typography scale.",
    ),
    "PAT-11": ModernDesignPattern(
        pattern_id="PAT-11",
        name="Adaptive Navigation Rail",
        category=PatternCategory.NAVIGATION,
        description="Navigation transforming from expanded sidebar (240px) to icon rail (64px) to bottom bar (64px mobile).",
        appropriate_use_cases=["Universal cross-platform web applications"],
        advantages=["Seamless ergonomic fit across all viewport widths without re-architecting routing"],
        limitations=["Requires tooltips on collapsed icon rail"],
        accessibility_considerations=["Declare `aria-label` on all icon-only rail triggers"],
        implementation_guidance="Media query container queries with spring width interpolation.",
    ),
    "PAT-12": ModernDesignPattern(
        pattern_id="PAT-12",
        name="Interactive Metric Sparkline Card",
        category=PatternCategory.DATA_DENSITY,
        description="Compact card with aggregate telemetry number, delta tag, and vector mini-sparkline.",
        appropriate_use_cases=["Performance dashboards", "Financial monitors", "API latency feeds"],
        advantages=["Conveys current state and historical trend in a single compact 112px tile"],
        limitations=["Not suitable for multi-series deep analytical zooming"],
        accessibility_considerations=["Must provide text alternative: e.g. 'Latency 24ms, down 8% over 24 hours'"],
        implementation_guidance="Inline vector SVG path with tabular numeric counter and status dot.",
    ),
    "PAT-13": ModernDesignPattern(
        pattern_id="PAT-13",
        name="Draggable Bottom Sheet (Mobile)",
        category=PatternCategory.LAYOUT,
        description="Swipe-to-dismiss bottom sheet overlay adapting desktop modal content for touch ergonomics.",
        appropriate_use_cases=["Mobile filter panels", "Quick actions", "Detail drawers"],
        advantages=["Within easy thumb reach on mobile touchscreens; natural gesture physics"],
        limitations=["Mobile-only pattern; must adapt to modal or popover on desktop"],
        accessibility_considerations=["Must provide explicit close button in addition to drag gesture"],
        implementation_guidance="Fixed bottom with `translate-y` touch tracking and velocity-based release threshold.",
    ),
    "PAT-14": ModernDesignPattern(
        pattern_id="PAT-14",
        name="Single-Pane Control Deck",
        category=PatternCategory.LAYOUT,
        description="High-efficiency single-viewport console packing controls, output, and telemetry with zero scrolling.",
        appropriate_use_cases=["CLI utilities", "Audio mixers", "Machine control panels", "Live debugger consoles"],
        advantages=["Total operational visibility without scroll disorientation"],
        limitations=["Requires strict container boundary management"],
        accessibility_considerations=["Complete keyboard tab-walk coverage across every control quadrant"],
        implementation_guidance="CSS Grid with 100vh / 100dvh bounds and localized scroll regions only.",
    ),
}
