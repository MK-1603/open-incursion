"""Specialized UI/UX Engineering Systems (v2.0).

Provides dedicated specifications for:
- AI UX Engineering (Streaming, Reasoning Collapsibles, Approvals, Memory)
- Data Visualization Engineering (Sparklines, Grids, Chart Accessibility)
- Form UX Engineering (Multi-step, Inline Validation, Autosave, Error Summaries)
- Platform-Specific UX (Web, iOS, Android, PWA, Desktop)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


# ==============================================================================
# 1. AI UX ENGINEERING (Agentic Swarms, Reasoning, Approval Digests)
# ==============================================================================

@dataclass
class AIUXSpecification:
    """Canonical specifications for AI chat and agentic interaction surfaces."""
    streaming_cursor_blink_ms: int = 800
    token_latency_badge: bool = True
    collapsible_reasoning_spring: str = "cubic-bezier(0.16, 1, 0.3, 1)"
    human_in_the_loop_approval: bool = True
    cryptographic_digest_badge: bool = True
    citations_and_grounding: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "streaming_cursor_ms": self.streaming_cursor_blink_ms,
            "token_latency_badge": self.token_latency_badge,
            "reasoning_spring": self.collapsible_reasoning_spring,
            "human_approval_required": self.human_in_the_loop_approval,
            "cryptographic_digest": self.cryptographic_digest_badge,
            "citations_supported": self.citations_and_grounding,
        }


# ==============================================================================
# 2. DATA VISUALIZATION ENGINEERING
# ==============================================================================

@dataclass
class DataVizChartSpec:
    chart_type: str
    accessible_palette: List[str]
    axis_stroke: str
    gridline_stroke: str
    tooltip_surface: str
    tabular_numerics: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.chart_type,
            "palette": self.accessible_palette,
            "axis_stroke": self.axis_stroke,
            "gridline_stroke": self.gridline_stroke,
            "tooltip_surface": self.tooltip_surface,
            "tabular_numerics": self.tabular_numerics,
        }


CANONICAL_CHART_SPECS: Dict[str, DataVizChartSpec] = {
    "sparkline": DataVizChartSpec(
        chart_type="sparkline",
        accessible_palette=["#3B82F6", "#10B981", "#EF4444"],
        axis_stroke="transparent",
        gridline_stroke="transparent",
        tooltip_surface="#18181C",
    ),
    "time-series": DataVizChartSpec(
        chart_type="time-series",
        accessible_palette=["#3B82F6", "#06B6D4", "#10B981", "#F59E0B"],
        axis_stroke="rgba(255, 255, 255, 0.15)",
        gridline_stroke="rgba(255, 255, 255, 0.05)",
        tooltip_surface="#111114",
    ),
    "bar-chart": DataVizChartSpec(
        chart_type="bar-chart",
        accessible_palette=["#4F46E5", "#06B6D4", "#F59E0B"],
        axis_stroke="rgba(255, 255, 255, 0.15)",
        gridline_stroke="rgba(255, 255, 255, 0.05)",
        tooltip_surface="#111114",
    ),
}


# ==============================================================================
# 3. FORM UX ENGINEERING
# ==============================================================================

@dataclass
class FormUXRules:
    inline_validation_delay_ms: int = 350
    autosave_indicator: bool = True
    error_summary_on_top: bool = True
    tab_walk_order: bool = True
    clear_recovery_copy: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "inline_validation_delay_ms": self.inline_validation_delay_ms,
            "autosave_supported": self.autosave_indicator,
            "error_summary_top": self.error_summary_on_top,
            "keyboard_tab_walk": self.tab_walk_order,
            "actionable_error_copy": self.clear_recovery_copy,
        }


# ==============================================================================
# 4. PLATFORM-SPECIFIC UX ENGINEERING
# ==============================================================================

class TargetPlatform(str, Enum):
    WEB = "web"
    IOS = "ios"
    ANDROID = "android"
    DESKTOP = "desktop"
    PWA = "pwa"


@dataclass
class PlatformUXSpec:
    platform: TargetPlatform
    touch_target_min: str
    safe_area_insets: bool
    back_button_behavior: str
    primary_hotkeys: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "platform": self.platform.value,
            "touch_target_min": self.touch_target_min,
            "safe_area_insets": self.safe_area_insets,
            "back_behavior": self.back_button_behavior,
            "hotkeys": self.primary_hotkeys,
        }


CANONICAL_PLATFORM_SPECS: Dict[TargetPlatform, PlatformUXSpec] = {
    TargetPlatform.WEB: PlatformUXSpec(
        platform=TargetPlatform.WEB,
        touch_target_min="44x44px (pointer) / 48x48px (touch)",
        safe_area_insets=False,
        back_button_behavior="Browser History API",
        primary_hotkeys=["Cmd+K / Ctrl+K", "Esc", "Tab"],
    ),
    TargetPlatform.IOS: PlatformUXSpec(
        platform=TargetPlatform.IOS,
        touch_target_min="48x48px",
        safe_area_insets=True,
        back_button_behavior="Interactive swipe-from-left edge gesture",
        primary_hotkeys=["Tap", "Long Press", "Swipe"],
    ),
    TargetPlatform.ANDROID: PlatformUXSpec(
        platform=TargetPlatform.ANDROID,
        touch_target_min="48x48px",
        safe_area_insets=True,
        back_button_behavior="System predictive back navigation gesture",
        primary_hotkeys=["Tap", "Back Gesture"],
    ),
    TargetPlatform.DESKTOP: PlatformUXSpec(
        platform=TargetPlatform.DESKTOP,
        touch_target_min="36x36px (fine pointer)",
        safe_area_insets=False,
        back_button_behavior="Window frame back button or hotkey",
        primary_hotkeys=["Cmd+K", "Cmd+W", "Cmd+Q", "Esc"],
    ),
}
