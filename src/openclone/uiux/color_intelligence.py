"""Color Intelligence System: WCAG 2.2 AA/AAA Contrast, 50-950 Scales, CVD Simulation & 3-Tier Tokens."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class ContrastValidationResult:
    pair_name: str
    foreground: str
    background: str
    ratio: float
    passes_aa_normal: bool  # >= 4.5
    passes_aa_large: bool   # >= 3.0
    passes_aaa_normal: bool # >= 7.0
    issue: Optional[str] = None


class ColorIntelligenceSystem:
    """Centralized Color Intelligence, 3-tier token mapping, and WCAG 2.2 validation."""

    @staticmethod
    def hex_to_rgb(hex_code: str) -> Tuple[int, int, int]:
        h = hex_code.strip().lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) >= 6:
            h = h[:6]
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

    @staticmethod
    def rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
        r, g, b = (max(0, min(255, int(c))) for c in rgb)
        return f"#{r:02x}{g:02x}{b:02x}"

    @classmethod
    def relative_luminance(cls, hex_code: str) -> float:
        r, g, b = cls.hex_to_rgb(hex_code)
        def _lin(c: int) -> float:
            s = c / 255.0
            return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
        return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)

    @classmethod
    def contrast_ratio(cls, fg_hex: str, bg_hex: str) -> float:
        l1 = cls.relative_luminance(fg_hex)
        l2 = cls.relative_luminance(bg_hex)
        lighter, darker = max(l1, l2), min(l1, l2)
        return round((lighter + 0.05) / (darker + 0.05), 2)

    @classmethod
    def apca_contrast(cls, fg_hex: str, bg_hex: str) -> float:
        """Compute APCA perceptual lightness contrast (Lc, -108 to +106)."""
        def _y(hex_code: str) -> float:
            r, g, b = cls.hex_to_rgb(hex_code)
            y = 0.2126729 * ((r / 255.0) ** 2.4) + 0.7151522 * ((g / 255.0) ** 2.4) + 0.0721750 * ((b / 255.0) ** 2.4)
            return y if y >= 0.022 else y + (0.022 - y) ** 1.414

        yt = _y(fg_hex)
        yb = _y(bg_hex)
        if abs(yb - yt) < 0.0005:
            return 0.0
        if yb > yt:  # dark text on light bg
            sapc = ((yb ** 0.56) - (yt ** 0.57)) * 1.14
            return round((sapc - 0.027) * 100.0, 1) if sapc >= 0.1 else 0.0
        sapc = ((yb ** 0.65) - (yt ** 0.62)) * 1.14
        return round((sapc + 0.027) * 100.0, 1) if sapc <= -0.1 else 0.0

    @classmethod
    def validate_pair(cls, pair_name: str, fg_hex: str, bg_hex: str, min_ratio: float = 4.5) -> ContrastValidationResult:
        ratio = cls.contrast_ratio(fg_hex, bg_hex)
        issue = None
        if ratio < min_ratio:
            issue = f"Contrast {ratio}:1 below required {min_ratio}:1 ({fg_hex} on {bg_hex})"
        return ContrastValidationResult(
            pair_name=pair_name,
            foreground=fg_hex,
            background=bg_hex,
            ratio=ratio,
            passes_aa_normal=ratio >= 4.5,
            passes_aa_large=ratio >= 3.0,
            passes_aaa_normal=ratio >= 7.0,
            issue=issue,
        )

    @classmethod
    def generate_scale(cls, base_hex: str) -> Dict[str, str]:
        """Generate 50..950 perceptual scale from any base hex color."""
        r, g, b = cls.hex_to_rgb(base_hex)
        factors = {
            "50": 0.92, "100": 0.84, "200": 0.68, "300": 0.48, "400": 0.24,
            "500": 0.0,
            "600": -0.18, "700": -0.36, "800": -0.54, "900": -0.72, "950": -0.84,
        }
        scale: Dict[str, str] = {}
        for step, f in factors.items():
            if f >= 0:
                nr = r + (255 - r) * f
                ng = g + (255 - g) * f
                nb = b + (255 - b) * f
            else:
                nr = r * (1.0 + f)
                ng = g * (1.0 + f)
                nb = b * (1.0 + f)
            scale[step] = cls.rgb_to_hex((int(round(nr)), int(round(ng)), int(round(nb))))
        return scale

    @classmethod
    def simulate_cvd(cls, hex_code: str, deficiency: str = "deuteranopia") -> str:
        """Approximate color vision deficiency projection (protanopia, deuteranopia, tritanopia)."""
        r, g, b = cls.hex_to_rgb(hex_code)
        matrices = {
            "protanopia": ((0.567, 0.433, 0.0), (0.558, 0.442, 0.0), (0.0, 0.242, 0.758)),
            "deuteranopia": ((0.625, 0.375, 0.0), (0.700, 0.300, 0.0), (0.0, 0.300, 0.700)),
            "tritanopia": ((0.950, 0.050, 0.0), (0.0, 0.433, 0.567), (0.0, 0.475, 0.525)),
        }
        m = matrices.get(deficiency.lower(), matrices["deuteranopia"])
        nr = int(round(r * m[0][0] + g * m[0][1] + b * m[0][2]))
        ng = int(round(r * m[1][0] + g * m[1][1] + b * m[1][2]))
        nb = int(round(r * m[2][0] + g * m[2][1] + b * m[2][2]))
        return cls.rgb_to_hex((nr, ng, nb))

    @classmethod
    def build_three_tier_tokens(cls, theme_name: str, palette: Dict[str, str]) -> Dict[str, Any]:
        """Build Primitive -> Semantic -> Component 3-tier token structure."""
        bg = palette["bg_canvas"]
        surface = palette["bg_surface"]
        fg = palette["text_primary"]
        fg_sec = palette["text_secondary"]
        accent = palette["accent"]
        accent_ink = palette["accent_ink"]
        border = palette["border_hairline"]

        primitives = {
            "color.neutral.scale": cls.generate_scale(surface),
            "color.accent.scale": cls.generate_scale(accent),
        }
        semantic = {
            "background": bg,
            "surface": surface,
            "foreground": fg,
            "foreground.muted": fg_sec,
            "primary": accent,
            "primary.foreground": accent_ink,
            "border": border,
        }
        component = {
            "button.primary.bg": accent,
            "button.primary.text": accent_ink,
            "card.bg": surface,
            "card.border": border,
            "input.bg": surface,
            "input.border": border,
        }
        validations = [
            asdict(cls.validate_pair("text_on_canvas", fg, bg, 4.5)),
            asdict(cls.validate_pair("text_on_surface", fg, surface, 4.5)),
            asdict(cls.validate_pair("secondary_on_surface", fg_sec, surface, 4.5)),
            asdict(cls.validate_pair("button_primary", accent_ink, accent, 4.5)),
        ]
        all_pass = all(v["passes_aa_normal"] for v in validations)
        return {
            "theme": theme_name,
            "primitive_tokens": primitives,
            "semantic_tokens": semantic,
            "component_tokens": component,
            "wcag_validations": validations,
            "wcag_aa_compliant": all_pass,
        }

    @classmethod
    def audit_css_colors(cls, css_text: str) -> Dict[str, Any]:
        """Audit CSS for semantic theme tokens, hardcoded hex leaks, and WCAG 2.2 AA contrast."""
        import re
        theme_blocks = re.findall(r"(?::root|\[data-theme=[^\]]+\])\s*\{([^}]*)\}", css_text, flags=re.S)
        outside_css = re.sub(r"(?::root|\[data-theme=[^\]]+\]|\[data-morphism=[^\]]+\])\s*\{[^}]*\}", "", css_text, flags=re.S)
        hardcoded_hex = re.findall(r"#[0-9a-fA-F]{3,8}\b", outside_css)

        parsed_themes: List[Dict[str, Any]] = []
        for idx, block in enumerate(theme_blocks):
            vars_map = dict(re.findall(r"--([a-zA-Z0-9_-]+)\s*:\s*(#[0-9a-fA-F]{3,8})", block))
            fg = vars_map.get("text-primary")
            fg_sec = vars_map.get("text-secondary")
            bg = vars_map.get("bg-canvas")
            surf = vars_map.get("bg-surface")
            term_fg = vars_map.get("terminal-text")
            term_bg = vars_map.get("terminal-bg")
            acc_hover = vars_map.get("accent-hover")
            acc_ink = vars_map.get("accent-ink")
            checks = []
            if fg and bg:
                checks.append(asdict(cls.validate_pair("text_on_canvas", fg, bg, 4.5)))
            if fg and surf:
                checks.append(asdict(cls.validate_pair("text_on_surface", fg, surf, 4.5)))
            if fg_sec and surf:
                checks.append(asdict(cls.validate_pair("secondary_on_surface", fg_sec, surf, 4.5)))
            if term_fg and term_bg:
                checks.append(asdict(cls.validate_pair("terminal_text_on_bg", term_fg, term_bg, 4.5)))
            if acc_hover and acc_ink:
                checks.append(asdict(cls.validate_pair("button_primary_hover", acc_ink, acc_hover, 4.5)))
            logo_pri = vars_map.get("logo-primary")
            if logo_pri and surf:
                checks.append(asdict(cls.validate_pair("logo_primary_on_surface", logo_pri, surf, 4.5)))
            if checks:
                parsed_themes.append({
                    "block_index": idx,
                    "passed": all(c["passes_aa_normal"] for c in checks),
                    "checks": checks,
                })

        all_themes_pass = bool(parsed_themes) and all(t["passed"] for t in parsed_themes)
        return {
            "passed": all_themes_pass,
            "theme_blocks_audited": len(parsed_themes),
            "hardcoded_hex_outside_tokens": len(hardcoded_hex),
            "themes": parsed_themes,
        }
