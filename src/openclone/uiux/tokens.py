"""Granular UI/UX Visual Engineering & Token System (v2.0).

Implements exact mathematical color intelligence (HEX, RGB, HSL, OKLCH, WCAG contrast),
systematic typography scales, 22-step spacing scale, dimension matrix,
border/radius specifications, elevation shadows, and the complete 15 UI operational states.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


# ==============================================================================
# 1. COLOR ENGINEERING (HEX, RGB, HSL, OKLCH, Contrast & Semantic Tokens)
# ==============================================================================

class ColorScaleStep(str, Enum):
    STEP_50 = "50"
    STEP_100 = "100"
    STEP_200 = "200"
    STEP_300 = "300"
    STEP_400 = "400"
    STEP_500 = "500"
    STEP_600 = "600"
    STEP_700 = "700"
    STEP_800 = "800"
    STEP_900 = "900"
    STEP_950 = "950"


@dataclass
class OKLCHColor:
    """OKLCH perceptual color space coordinates (L: 0-1, C: 0-0.4, H: 0-360)."""
    lightness: float
    chroma: float
    hue: float

    def to_css(self) -> str:
        return f"oklch({self.lightness:.3f} {self.chroma:.3f} {self.hue:.1f})"


@dataclass
class ColorToken:
    """Complete multi-representation color token."""
    name: str
    hex_code: str
    rgb: Tuple[int, int, int]
    hsl: Tuple[float, float, float]
    oklch: OKLCHColor
    role: str
    relative_luminance: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "hex": self.hex_code,
            "rgb": f"rgb({self.rgb[0]}, {self.rgb[1]}, {self.rgb[2]})",
            "hsl": f"hsl({self.hsl[0]:.1f}, {self.hsl[1]:.1f}%, {self.hsl[2]:.1f}%)",
            "oklch": self.oklch.to_css(),
            "role": self.role,
            "luminance": round(self.relative_luminance, 4),
        }


class ColorEngine:
    """Mathematical color conversions, OKLCH approximations, and WCAG 2.2 contrast evaluation."""

    @staticmethod
    def hex_to_rgb(hex_code: str) -> Tuple[int, int, int]:
        clean = hex_code.lstrip("#").strip()
        if len(clean) == 3:
            clean = "".join([c * 2 for c in clean])
        if len(clean) != 6:
            raise ValueError(f"Invalid hex code: '{hex_code}'")
        return int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16)

    @staticmethod
    def rgb_to_hex(r: int, g: int, b: int) -> str:
        r = max(0, min(255, int(r)))
        g = max(0, min(255, int(g)))
        b = max(0, min(255, int(b)))
        return f"#{r:02X}{g:02X}{b:02X}"

    @classmethod
    def rgb_to_hsl(cls, r: int, g: int, b: int) -> Tuple[float, float, float]:
        r_norm, g_norm, b_norm = r / 255.0, g / 255.0, b / 255.0
        c_max = max(r_norm, g_norm, b_norm)
        c_min = min(r_norm, g_norm, b_norm)
        delta = c_max - c_min

        l = (c_max + c_min) / 2.0

        if delta == 0:
            h = 0.0
            s = 0.0
        else:
            s = delta / (1.0 - abs(2.0 * l - 1.0))
            if c_max == r_norm:
                h = 60.0 * (((g_norm - b_norm) / delta) % 6.0)
            elif c_max == g_norm:
                h = 60.0 * (((b_norm - r_norm) / delta) + 2.0)
            else:
                h = 60.0 * (((r_norm - g_norm) / delta) + 4.0)

        return round(h, 1), round(s * 100.0, 1), round(l * 100.0, 1)

    @classmethod
    def relative_luminance(cls, r: int, g: int, b: int) -> float:
        """WCAG standard relative luminance."""
        def channel_lum(val: int) -> float:
            c = val / 255.0
            return c / 12.92 if c <= 0.03928 else math.pow((c + 0.055) / 1.055, 2.4)

        return 0.2126 * channel_lum(r) + 0.7152 * channel_lum(g) + 0.0722 * channel_lum(b)

    @classmethod
    def rgb_to_oklch(cls, r: int, g: int, b: int) -> OKLCHColor:
        """Calculate OKLCH color coordinates from sRGB via linear RGB and LMS color matrices."""
        def to_linear(c: float) -> float:
            return c / 12.92 if c <= 0.04045 else math.pow((c + 0.055) / 1.055, 2.4)

        lr, lg, lb = to_linear(r / 255.0), to_linear(g / 255.0), to_linear(b / 255.0)

        l_ = math.pow(max(0.0, 0.4122214708 * lr + 0.5363325363 * lg + 0.0514459929 * lb), 1.0 / 3.0)
        m_ = math.pow(max(0.0, 0.2119034982 * lr + 0.6806995451 * lg + 0.1073969566 * lb), 1.0 / 3.0)
        s_ = math.pow(max(0.0, 0.0883024619 * lr + 0.2817188376 * lg + 0.6299787005 * lb), 1.0 / 3.0)

        L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
        a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
        b_coord = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_

        C = math.sqrt(a * a + b_coord * b_coord)
        H = (math.atan2(b_coord, a) * 180.0 / math.pi) % 360.0

        return OKLCHColor(lightness=round(L, 3), chroma=round(C, 3), hue=round(H, 1))

    @classmethod
    def calculate_contrast(cls, hex1: str, hex2: str) -> float:
        """Compute WCAG 2.1 contrast ratio between two hex colors."""
        lum1 = cls.relative_luminance(*cls.hex_to_rgb(hex1))
        lum2 = cls.relative_luminance(*cls.hex_to_rgb(hex2))
        lighter, darker = max(lum1, lum2), min(lum1, lum2)
        return round((lighter + 0.05) / (darker + 0.05), 2)

    @classmethod
    def create_color_token(cls, name: str, hex_code: str, role: str) -> ColorToken:
        rgb = cls.hex_to_rgb(hex_code)
        hsl = cls.rgb_to_hsl(*rgb)
        oklch = cls.rgb_to_oklch(*rgb)
        lum = cls.relative_luminance(*rgb)
        return ColorToken(name=name, hex_code=hex_code, rgb=rgb, hsl=hsl, oklch=oklch, role=role, relative_luminance=lum)


# ==============================================================================
# 2. TYPOGRAPHY SCALES & TOKENS
# ==============================================================================

@dataclass
class TypographyToken:
    name: str
    font_size_px: int
    font_size_rem: float
    line_height_px: int
    line_height_ratio: float
    font_weight: int
    letter_spacing_em: float
    text_transform: str = "none"
    role: str = ""

    def to_css(self) -> str:
        return (
            f"font-size: {self.font_size_rem:.3f}rem; "
            f"line-height: {self.line_height_px}px; "
            f"font-weight: {self.font_weight}; "
            f"letter-spacing: {self.letter_spacing_em:.3f}em;"
        )


CANONICAL_TYPOGRAPHY_SCALE: Dict[str, TypographyToken] = {
    "display-xl": TypographyToken("display-xl", 48, 3.0, 56, 1.167, 700, -0.03, role="Hero headline on desktop"),
    "display-lg": TypographyToken("display-lg", 40, 2.5, 48, 1.200, 700, -0.025, role="Primary page hero"),
    "display-md": TypographyToken("display-md", 36, 2.25, 44, 1.222, 700, -0.025, role="Prominent section title"),
    "heading-h1": TypographyToken("heading-h1", 32, 2.0, 40, 1.250, 600, -0.02, role="H1 Page Heading"),
    "heading-h2": TypographyToken("heading-h2", 24, 1.5, 32, 1.333, 600, -0.02, role="H2 Section Heading"),
    "heading-h3": TypographyToken("heading-h3", 20, 1.25, 28, 1.400, 600, -0.015, role="H3 Subsection Heading"),
    "heading-h4": TypographyToken("heading-h4", 18, 1.125, 26, 1.444, 600, -0.01, role="H4 Card Heading"),
    "heading-h5": TypographyToken("heading-h5", 16, 1.0, 24, 1.500, 600, -0.005, role="H5 Subsection / Modal Title"),
    "heading-h6": TypographyToken("heading-h6", 14, 0.875, 20, 1.429, 600, 0.0, role="H6 Small Heading / Overline"),
    "body-xl": TypographyToken("body-xl", 18, 1.125, 28, 1.556, 400, -0.005, role="Lead body text / Subheading"),
    "body-lg": TypographyToken("body-lg", 16, 1.0, 24, 1.500, 400, 0.0, role="Featured reading body copy"),
    "body-md": TypographyToken("body-md", 14, 0.875, 20, 1.429, 400, 0.0, role="Standard application body text"),
    "body-sm": TypographyToken("body-sm", 12, 0.75, 16, 1.333, 400, 0.005, role="Secondary body text"),
    "caption": TypographyToken("caption", 11, 0.6875, 14, 1.273, 500, 0.01, role="Form hints, timestamps, footer copy"),
    "overline": TypographyToken("overline", 11, 0.6875, 14, 1.273, 600, 0.05, text_transform="uppercase", role="Category pill / Section kicker"),
    "label": TypographyToken("label", 13, 0.8125, 18, 1.385, 500, 0.0, role="Input form labels & table headers"),
    "helper-text": TypographyToken("helper-text", 12, 0.75, 16, 1.333, 400, 0.0, role="Form field validation helper"),
    "code-text": TypographyToken("code-text", 13, 0.8125, 18, 1.385, 400, 0.0, role="Monospaced code & tabular numerics"),
}


# ==============================================================================
# 3. SPACING SCALE (22 Granular Steps)
# ==============================================================================

CANONICAL_SPACING_SCALE: Dict[int, str] = {
    0: "0px",
    1: "1px",
    2: "2px",
    4: "4px",
    6: "6px",
    8: "8px",
    10: "10px",
    12: "12px",
    14: "14px",
    16: "16px",
    20: "20px",
    24: "24px",
    28: "28px",
    32: "32px",
    40: "40px",
    48: "48px",
    56: "56px",
    64: "64px",
    72: "72px",
    80: "80px",
    96: "96px",
    128: "128px",
}


# ==============================================================================
# 4. DIMENSION ENGINEERING
# ==============================================================================

@dataclass
class ComponentDimensionSpec:
    name: str
    height: str
    padding_x: str
    padding_y: str
    font_size: str
    icon_size: str
    border_radius: str


BUTTON_DIMENSIONS: Dict[str, ComponentDimensionSpec] = {
    "sm": ComponentDimensionSpec("button-sm", "28px", "10px", "4px", "12px", "14px", "6px"),
    "md": ComponentDimensionSpec("button-md", "36px", "14px", "6px", "14px", "16px", "8px"),
    "lg": ComponentDimensionSpec("button-lg", "44px", "18px", "8px", "16px", "18px", "8px"),
    "xl": ComponentDimensionSpec("button-xl", "52px", "24px", "12px", "18px", "20px", "10px"),
}

INPUT_DIMENSIONS: Dict[str, ComponentDimensionSpec] = {
    "sm": ComponentDimensionSpec("input-sm", "28px", "8px", "4px", "12px", "14px", "6px"),
    "md": ComponentDimensionSpec("input-md", "36px", "12px", "6px", "14px", "16px", "8px"),
    "lg": ComponentDimensionSpec("input-lg", "44px", "16px", "8px", "16px", "18px", "8px"),
}

CONTAINER_MAX_WIDTHS: Dict[str, str] = {
    "edge-aligned": "100%",
    "full-bleed": "100%",
    "compact": "448px",
    "standard": "100%",
    "dashboard": "100%",
    "fluid-wide": "100%",
}

LAYOUT_EDGE_TOKENS: Dict[str, str] = {
    "--ui-container-width": "100%",
    "--gutter": "clamp(16px, 3vw, 48px)",
    "--nav-h": "64px",
    "--ui-gutter-inline": "var(--gutter)",
    "--ui-edge-symmetry": "equal",
    "--ui-overflow-x": "clip",
}

CANONICAL_THEME_TOKENS: Dict[str, str] = {
    "--bg-primary": "#09090b",
    "--bg-surface": "#121215",
    "--bg-elevated": "#18181b",
    "--border-subtle": "#27272a",
    "--border-strong": "#3f3f46",
    "--text-primary": "#fafafa",
    "--text-secondary": "#a1a1aa",
    "--text-muted": "#71717a",
    "--accent-primary": "#ffffff",
    "--accent-hover": "#e4e4e7",
    "--accent-ink": "#09090b",
    "--accent-danger": "#ef4444",
    "--accent-success": "#10b981",
    "--terminal-bg": "#111114",
    "--terminal-text": "#e4e4e7",
    "--logo-primary": "var(--text-primary)",
    "--logo-accent": "var(--accent-primary)",
    "--gutter": LAYOUT_EDGE_TOKENS["--gutter"],
    "--nav-h": LAYOUT_EDGE_TOKENS["--nav-h"],
    "--ease-spring": "cubic-bezier(0.16, 1, 0.3, 1)",
    "--ease-bounce": "cubic-bezier(0.34, 1.56, 0.64, 1)",
    "--duration-snap": "150ms",
    "--duration-smooth": "250ms",
    "--font-sans": "'Geist', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    "--font-mono": "'Geist Mono', 'JetBrains Mono', monospace",
}


def export_premium_css() -> str:
    """Generate canonical Tier-1 CSS from tokens.py as the single source of truth."""
    token_lines = "\n".join(f"  {k}: {v};" for k, v in CANONICAL_THEME_TOKENS.items())
    return (
        ":root {\n"
        f"{token_lines}\n"
        "}\n\n"
        "html, body {\n"
        "  width: 100%;\n"
        "  overflow-x: clip;\n"
        "}\n\n"
        "body {\n"
        "  background-color: var(--bg-primary);\n"
        "  color: var(--text-primary);\n"
        "  font-family: var(--font-sans);\n"
        "  letter-spacing: -0.015em;\n"
        "  -webkit-font-smoothing: antialiased;\n"
        "}\n\n"
        "button, a, input, select {\n"
        "  transition: transform var(--duration-snap) var(--ease-spring), "
        "background-color var(--duration-snap) var(--ease-spring), "
        "border-color var(--duration-snap) var(--ease-spring);\n"
        "}\n\n"
        "button:hover {\n"
        "  transform: translateY(-1px);\n"
        "}\n\n"
        "button:active {\n"
        "  transform: translateY(1px) scale(0.98);\n"
        "}\n\n"
        ".ui-skeleton {\n"
        "  background: linear-gradient(90deg, var(--bg-elevated) 25%, var(--border-subtle) 50%, var(--bg-elevated) 75%);\n"
        "  background-size: 200% 100%;\n"
        "  animation: ui-shimmer 1.5s infinite;\n"
        "  border-radius: 6px;\n"
        "}\n\n"
        "@keyframes ui-shimmer {\n"
        "  0% { background-position: 200% 0; }\n"
        "  100% { background-position: -200% 0; }\n"
        "}\n"
        "@media (prefers-reduced-motion: reduce) {\n"
        "  button:hover, button:active { transform: none; }\n"
        "  .ui-skeleton { animation: none; }\n"
        "}"
    )


# ==============================================================================
# 5. BORDERS, RADII, AND ELEVATION SHADOWS
# ==============================================================================

BORDER_RADII: Dict[str, str] = {
    "none": "0px",
    "xs": "4px",
    "sm": "6px",
    "md": "8px",
    "lg": "12px",
    "xl": "16px",
    "2xl": "24px",
    "full": "9999px",
}

ELEVATION_SHADOWS: Dict[int, str] = {
    0: "none",
    1: "0 1px 2px 0 rgba(0, 0, 0, 0.4)",
    2: "0 4px 6px -1px rgba(0, 0, 0, 0.5), 0 2px 4px -2px rgba(0, 0, 0, 0.5)",
    3: "0 10px 15px -3px rgba(0, 0, 0, 0.6), 0 4px 6px -4px rgba(0, 0, 0, 0.6)",
    4: "0 20px 25px -5px rgba(0, 0, 0, 0.7), 0 8px 10px -6px rgba(0, 0, 0, 0.7)",
    5: "0 25px 50px -12px rgba(0, 0, 0, 0.85)",
}

SPECULAR_TOP_LIGHT: str = "inset 0 1px 0 0 rgba(255, 255, 255, 0.06)"


# ==============================================================================
# 6. COMPLETE 15 UI OPERATIONAL STATES (v2.0)
# ==============================================================================

class UIState(str, Enum):
    """The complete 15 canonical operational UI states."""
    DEFAULT = "default"
    HOVER = "hover"
    FOCUS = "focus"
    ACTIVE = "active"
    SELECTED = "selected"
    DISABLED = "disabled"
    LOADING = "loading"
    SKELETON = "skeleton"
    EMPTY = "empty"
    ERROR = "error"
    SUCCESS = "success"
    VALIDATION = "validation"
    OFFLINE = "offline"
    PERMISSION_DENIED = "permission_denied"
    PARTIAL_DATA = "partial_data"


# Backward compatibility alias
InteractionState = UIState


@dataclass
class UIStateSpecification:
    """Canonical specification and CSS rules for an operational UI state."""
    state: UIState
    description: str
    visual_feedback: str
    accessibility_requirement: str
    example_css: str


CANONICAL_UI_STATES: Dict[UIState, UIStateSpecification] = {
    UIState.DEFAULT: UIStateSpecification(
        state=UIState.DEFAULT,
        description="Resting state under normal operating conditions.",
        visual_feedback="Base surface tone, standard 1px border, subtle resting shadow.",
        accessibility_requirement="Baseline text contrast >= 4.5:1 (7:1 for obsidian).",
        example_css="background: var(--surface-2); border: 1px solid var(--border-subtle);",
    ),
    UIState.HOVER: UIStateSpecification(
        state=UIState.HOVER,
        description="Pointer hovering over interactive target.",
        visual_feedback="2px lift (translateY(-2px)) or surface illumination step.",
        accessibility_requirement="Must also be accessible via keyboard focus.",
        example_css="transform: translateY(-2px); border-color: var(--border-strong);",
    ),
    UIState.FOCUS: UIStateSpecification(
        state=UIState.FOCUS,
        description="Keyboard or programmatic focus-visible landed on control.",
        visual_feedback="High-contrast 2px outline in primary accent with 2px offset.",
        accessibility_requirement="Strict WCAG 2.4.7 focus visibility; never suppress outline.",
        example_css="outline: 2px solid var(--accent-primary); outline-offset: 2px;",
    ),
    UIState.ACTIVE: UIStateSpecification(
        state=UIState.ACTIVE,
        description="Control actively pressed / clicked by user.",
        visual_feedback="1px downward depression (translateY(1px) scale(0.985)) with instant 90ms release.",
        accessibility_requirement="Tactile feedback confirmation for touch and pointer.",
        example_css="transform: translateY(1px) scale(0.985);",
    ),
    UIState.SELECTED: UIStateSpecification(
        state=UIState.SELECTED,
        description="Item or row actively chosen or toggled on.",
        visual_feedback="Accent surface tint (5-10% opacity) and distinct checkmark or border.",
        accessibility_requirement="Declare aria-selected='true' or aria-checked='true'.",
        example_css="background: rgba(59, 130, 246, 0.1); border-color: #3B82F6;",
    ),
    UIState.DISABLED: UIStateSpecification(
        state=UIState.DISABLED,
        description="Control temporarily inactive or unavailable.",
        visual_feedback="Opacity 0.45, cursor: not-allowed, pointer-events: none.",
        accessibility_requirement="Declare aria-disabled='true'; explain why if clicked.",
        example_css="opacity: 0.45; cursor: not-allowed; pointer-events: none;",
    ),
    UIState.LOADING: UIStateSpecification(
        state=UIState.LOADING,
        description="Action in progress with indeterminate or progress duration.",
        visual_feedback="Compact spinner or inline progress bar inside button.",
        accessibility_requirement="Declare aria-busy='true' and announce via screen reader.",
        example_css="cursor: wait; opacity: 0.8;",
    ),
    UIState.SKELETON: UIStateSpecification(
        state=UIState.SKELETON,
        description="Initial load placeholder matching incoming content layout.",
        visual_feedback="Shimmering animated gradient mask running strictly on GPU compositor.",
        accessibility_requirement="Preserve fixed container bounds (CLS < 0.05).",
        example_css="background: linear-gradient(90deg, #18181C 25%, #27272A 50%, #18181C 75%);",
    ),
    UIState.EMPTY: UIStateSpecification(
        state=UIState.EMPTY,
        description="Container or table has zero data records.",
        visual_feedback="Structured empty state card with authentic vector mark and primary CTA.",
        accessibility_requirement="Clear explanation that zero items currently exist.",
        example_css="padding: 48px; text-align: center;",
    ),
    UIState.ERROR: UIStateSpecification(
        state=UIState.ERROR,
        description="Input validation failed or operation encountered failure.",
        visual_feedback="High-contrast rose border (#EF4444) and helper error message.",
        accessibility_requirement="Declare aria-invalid='true' and link error via aria-describedby.",
        example_css="border-color: #EF4444; color: #FCA5A5;",
    ),
    UIState.SUCCESS: UIStateSpecification(
        state=UIState.SUCCESS,
        description="Operation completed or input validated successfully.",
        visual_feedback="Emerald border (#10B981) and subtle checkmark icon.",
        accessibility_requirement="Announce success state via polite live region.",
        example_css="border-color: #10B981; color: #6EE7B7;",
    ),
    UIState.VALIDATION: UIStateSpecification(
        state=UIState.VALIDATION,
        description="Asynchronous inline field validation in progress.",
        visual_feedback="Subtle pulsating dot next to input field.",
        accessibility_requirement="Do not lock UI while validating in background.",
        example_css="border-color: #F59E0B;",
    ),
    UIState.OFFLINE: UIStateSpecification(
        state=UIState.OFFLINE,
        description="Network connection lost; operating in local cached mode.",
        visual_feedback="Yellow/Amber banner with offline indicator and retry button.",
        accessibility_requirement="Inform user that mutations will sync upon reconnect.",
        example_css="background: rgba(245, 158, 11, 0.15); border-color: #F59E0B;",
    ),
    UIState.PERMISSION_DENIED: UIStateSpecification(
        state=UIState.PERMISSION_DENIED,
        description="Authenticated user lacks necessary role privileges.",
        visual_feedback="Shield lock icon with 'Access Restricted' title and request link.",
        accessibility_requirement="Provide clear explanation and contact administrator CTA.",
        example_css="background: var(--surface-1); border: 1px dashed var(--border-strong);",
    ),
    UIState.PARTIAL_DATA: UIStateSpecification(
        state=UIState.PARTIAL_DATA,
        description="Secondary service degraded; primary data loaded with fallback.",
        visual_feedback="Telemetry card loaded with subtle 'Service Degraded' warning badge.",
        accessibility_requirement="Differentiate between verified and unverified telemetry.",
        example_css="opacity: 0.9;",
    ),
}
