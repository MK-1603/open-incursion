"""Canonical Reusable Component Classification and Specifications.

Covers Foundation, Navigation, Data, Feedback, Overlay, and Application Layout components
with strict 6-state contracts, dimensional bounds, and accessibility attributes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from openclone.uiux.tokens import InteractionState, BUTTON_DIMENSIONS, INPUT_DIMENSIONS


class ComponentCategory(str, Enum):
    FOUNDATION = "foundation"
    NAVIGATION = "navigation"
    DATA = "data"
    FEEDBACK = "feedback"
    OVERLAY = "overlay"
    APPLICATION = "application"


@dataclass
class ComponentSpec:
    """Canonical specification for an interface component."""
    name: str
    category: ComponentCategory
    description: str
    variants: List[str]
    supported_states: List[InteractionState]
    dimensions: Dict[str, str]
    aria_roles: List[str]
    guidelines: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category.value,
            "description": self.description,
            "variants": self.variants,
            "supported_states": [s.value for s in self.supported_states],
            "dimensions": self.dimensions,
            "aria_roles": self.aria_roles,
            "guidelines": self.guidelines,
        }


CANONICAL_COMPONENT_CATALOG: Dict[str, ComponentSpec] = {
    # Foundation
    "Button": ComponentSpec(
        name="Button",
        category=ComponentCategory.FOUNDATION,
        description="Primary tactile trigger for user actions.",
        variants=["primary", "secondary", "ghost", "outline", "destructive"],
        supported_states=[
            InteractionState.DEFAULT,
            InteractionState.HOVER,
            InteractionState.FOCUS,
            InteractionState.ACTIVE,
            InteractionState.DISABLED,
            InteractionState.LOADING,
        ],
        dimensions={"sm": "28px", "md": "36px", "lg": "44px", "xl": "52px"},
        aria_roles=["button"],
        guidelines=[
            "Depress by 1px and scale 0.985 on :active.",
            "Display spinner and aria-busy='true' in LOADING state.",
            "Maintain 2px focus ring with 2px offset.",
        ],
    ),
    "Input": ComponentSpec(
        name="Input",
        category=ComponentCategory.FOUNDATION,
        description="Single-line textual input control.",
        variants=["default", "filled", "error", "success"],
        supported_states=[
            InteractionState.DEFAULT,
            InteractionState.HOVER,
            InteractionState.FOCUS,
            InteractionState.DISABLED,
            InteractionState.ERROR,
            InteractionState.SUCCESS,
        ],
        dimensions={"sm": "28px", "md": "36px", "lg": "44px"},
        aria_roles=["textbox"],
        guidelines=[
            "Label must be explicitly associated via htmlFor / id.",
            "Show inline helper or error message linked via aria-describedby.",
            "Transition border color smoothly over 140ms on focus.",
        ],
    ),
    "Checkbox": ComponentSpec(
        name="Checkbox",
        category=ComponentCategory.FOUNDATION,
        description="Binary or indeterminate toggle selection.",
        variants=["default", "card-tile"],
        supported_states=[
            InteractionState.DEFAULT,
            InteractionState.HOVER,
            InteractionState.FOCUS,
            InteractionState.SELECTED,
            InteractionState.DISABLED,
        ],
        dimensions={"box": "16px x 16px", "touch-target": "44px x 44px"},
        aria_roles=["checkbox"],
        guidelines=[
            "Checkmark scales from 70% to 100% on select.",
            "Provide minimum 44x44px invisible tap target bounding box.",
        ],
    ),
    "Switch": ComponentSpec(
        name="Switch",
        category=ComponentCategory.FOUNDATION,
        description="Instant toggle activation for features or settings.",
        variants=["default", "compact"],
        supported_states=[
            InteractionState.DEFAULT,
            InteractionState.HOVER,
            InteractionState.FOCUS,
            InteractionState.ACTIVE,
            InteractionState.DISABLED,
        ],
        dimensions={"track": "36px x 20px", "knob": "16px x 16px"},
        aria_roles=["switch"],
        guidelines=[
            "Knob slides 16px via transform with 180ms spring ease.",
            "Respect aria-checked state.",
        ],
    ),

    # Navigation
    "Navbar": ComponentSpec(
        name="Navbar",
        category=ComponentCategory.NAVIGATION,
        description="Global top navigation bar with brand anchor and utilities.",
        variants=["sticky", "floating", "transparent-scrolled"],
        supported_states=[InteractionState.DEFAULT],
        dimensions={"height": "56px (compact) / 64px (standard)"},
        aria_roles=["navigation"],
        guidelines=[
            "Stick to top of viewport with backdrop blur and 1px border bottom.",
            "Current route highlighted with aria-current='page'.",
        ],
    ),
    "Sidebar": ComponentSpec(
        name="Sidebar",
        category=ComponentCategory.NAVIGATION,
        description="Multi-tier vertical navigation drawer.",
        variants=["expanded", "collapsed-rail", "floating-sheet"],
        supported_states=[InteractionState.DEFAULT, InteractionState.HOVER],
        dimensions={"expanded": "240px", "collapsed": "64px"},
        aria_roles=["navigation", "complementary"],
        guidelines=[
            "Smooth 240ms spring width transition without content layout thrashing.",
            "Show tooltip labels when collapsed in icon rail mode.",
        ],
    ),
    "Tabs": ComponentSpec(
        name="Tabs",
        category=ComponentCategory.NAVIGATION,
        description="Segmented view controller switching panels in place.",
        variants=["line-indicator", "pill-segmented", "card-box"],
        supported_states=[InteractionState.DEFAULT, InteractionState.HOVER, InteractionState.SELECTED],
        dimensions={"height": "36px"},
        aria_roles=["tablist", "tab", "tabpanel"],
        guidelines=[
            "Active indicator slides horizontally via transform.",
            "Full keyboard support with ArrowLeft / ArrowRight navigation.",
        ],
    ),

    # Data
    "Table": ComponentSpec(
        name="Table",
        category=ComponentCategory.DATA,
        description="High-density tabular data presentation.",
        variants=["bordered", "zebra", "compact"],
        supported_states=[InteractionState.DEFAULT, InteractionState.HOVER, InteractionState.SELECTED, InteractionState.EMPTY],
        dimensions={"row-height-compact": "32px", "row-height-standard": "44px"},
        aria_roles=["table", "grid"],
        guidelines=[
            "Sticky table header with 1px bottom border.",
            "Tabular numeric alignment on numerical columns (`text-right tabular-nums`).",
            "Structured empty state when row count is zero.",
        ],
    ),
    "StatisticCard": ComponentSpec(
        name="StatisticCard",
        category=ComponentCategory.DATA,
        description="21.dev style metric tile with sparkline and telemetry delta.",
        variants=["compact", "sparkline", "progress-gauge"],
        supported_states=[InteractionState.DEFAULT, InteractionState.HOVER],
        dimensions={"min-height": "112px"},
        aria_roles=["region"],
        guidelines=[
            "Surface Layer 2 obsidian background with top specular light highlight.",
            "Delta badge (positive: emerald, negative: rose) with tabular numeric percent.",
        ],
    ),

    # Feedback
    "Alert": ComponentSpec(
        name="Alert",
        category=ComponentCategory.FEEDBACK,
        description="Contextual inline notification banner.",
        variants=["info", "success", "warning", "destructive"],
        supported_states=[InteractionState.DEFAULT],
        dimensions={"padding": "12px 16px"},
        aria_roles=["alert"],
        guidelines=[
            "High contrast icon matching semantic severity.",
            "Dismissible close action with 44px tap target.",
        ],
    ),
    "Skeleton": ComponentSpec(
        name="Skeleton",
        category=ComponentCategory.FEEDBACK,
        description="Pulsing placeholder mask displayed during asynchronous data fetching.",
        variants=["text-line", "circular-avatar", "card-block"],
        supported_states=[InteractionState.LOADING],
        dimensions={"flexible": "Matches target content boundaries"},
        aria_roles=["presentation"],
        guidelines=[
            "Shimmer gradient mask running on GPU compositor.",
            "Never shift layout once data arrives (CLS < 0.05).",
        ],
    ),

    # Overlay
    "Modal": ComponentSpec(
        name="Modal",
        category=ComponentCategory.OVERLAY,
        description="Focus-trapping dialog overlay interrupting current workflow.",
        variants=["alert-dialog", "standard-dialog", "full-screen"],
        supported_states=[InteractionState.DEFAULT],
        dimensions={"sm": "400px", "md": "560px", "lg": "720px", "full": "100vw x 100vh"},
        aria_roles=["dialog"],
        guidelines=[
            "Trap keyboard focus within modal while active.",
            "Close on ESC key and backdrop click.",
            "Entrance: 200ms spring scale (0.96 -> 1.0) with backdrop blur.",
        ],
    ),
    "CommandPalette": ComponentSpec(
        name="CommandPalette",
        category=ComponentCategory.OVERLAY,
        description="21.dev style global command search and shortcut execution hub.",
        variants=["floating-centered"],
        supported_states=[InteractionState.DEFAULT, InteractionState.HOVER, InteractionState.SELECTED],
        dimensions={"width": "640px", "max-height": "420px"},
        aria_roles=["dialog", "combobox"],
        guidelines=[
            "Triggered via Cmd+K / Ctrl+K globally.",
            "Arrow Up/Down selection with instantaneous preview.",
            "Kbd shortcut hint badges (<kbd>ESC</kbd>, <kbd>↵</kbd>).",
        ],
    ),

    # Application Layout
    "DashboardLayout": ComponentSpec(
        name="DashboardLayout",
        category=ComponentCategory.APPLICATION,
        description="Master shell comprising sidebar, header, breadcrumbs, and main viewport.",
        variants=["sidebar-fixed", "sidebar-collapsible", "stacked-nav"],
        supported_states=[InteractionState.DEFAULT],
        dimensions={"max-width": "1536px", "header-height": "56px"},
        aria_roles=["main"],
        guidelines=[
            "Main content area takes flex-1 with overflow-y-auto.",
            "Maintains 16px/24px padding at desktop, 12px at mobile.",
        ],
    ),
}
