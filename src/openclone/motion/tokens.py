"""Centralized Motion Design Tokens & 17 Reusable Animation Presets."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List


DURATION_TOKENS: Dict[str, int] = {
    "instant": 100,
    "snap": 150,
    "fast": 220,
    "normal": 340,
    "smooth": 480,
    "slow": 680,
    "dramatic": 900,
}

EASING_TOKENS: Dict[str, str] = {
    "spring": "cubic-bezier(0.16, 1, 0.3, 1)",
    "silky_out": "cubic-bezier(0.22, 1, 0.36, 1)",
    "ease_in_out": "cubic-bezier(0.4, 0, 0.2, 1)",
    "linear": "linear",
}

SPRING_CONFIGS: Dict[str, Dict[str, float]] = {
    "snappy": {"stiffness": 380, "damping": 30, "mass": 0.8},
    "gentle": {"stiffness": 240, "damping": 26, "mass": 1.0},
    "tactile": {"stiffness": 320, "damping": 28, "mass": 0.9},
}

STAGGER_INTERVALS_MS: Dict[str, int] = {
    "tight": 40,
    "standard": 60,
    "editorial": 80,
}


@dataclass
class AnimationPreset:
    name: str
    category: str
    duration_ms: int
    easing: str
    properties: List[str]
    from_state: Dict[str, Any]
    to_state: Dict[str, Any]
    reduced_motion_fallback: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


ANIMATION_PRESETS: Dict[str, AnimationPreset] = {
    "FadeIn": AnimationPreset("FadeIn", "opacity", 340, EASING_TOKENS["silky_out"], ["opacity"], {"opacity": 0}, {"opacity": 1}, {"opacity": 1}),
    "FadeOut": AnimationPreset("FadeOut", "opacity", 220, EASING_TOKENS["ease_in_out"], ["opacity"], {"opacity": 1}, {"opacity": 0}, {"opacity": 0}),
    "SlideUp": AnimationPreset("SlideUp", "entrance", 480, EASING_TOKENS["silky_out"], ["opacity", "transform"], {"opacity": 0, "y": 20}, {"opacity": 1, "y": 0}, {"opacity": 1, "y": 0}),
    "SlideDown": AnimationPreset("SlideDown", "entrance", 480, EASING_TOKENS["silky_out"], ["opacity", "transform"], {"opacity": 0, "y": -20}, {"opacity": 1, "y": 0}, {"opacity": 1, "y": 0}),
    "SlideLeft": AnimationPreset("SlideLeft", "entrance", 480, EASING_TOKENS["silky_out"], ["opacity", "transform"], {"opacity": 0, "x": 24}, {"opacity": 1, "x": 0}, {"opacity": 1, "x": 0}),
    "SlideRight": AnimationPreset("SlideRight", "entrance", 480, EASING_TOKENS["silky_out"], ["opacity", "transform"], {"opacity": 0, "x": -24}, {"opacity": 1, "x": 0}, {"opacity": 1, "x": 0}),
    "ScaleIn": AnimationPreset("ScaleIn", "scale", 340, EASING_TOKENS["spring"], ["opacity", "transform"], {"opacity": 0, "scale": 0.96}, {"opacity": 1, "scale": 1.0}, {"opacity": 1, "scale": 1.0}),
    "ScaleOut": AnimationPreset("ScaleOut", "scale", 220, EASING_TOKENS["ease_in_out"], ["opacity", "transform"], {"opacity": 1, "scale": 1.0}, {"opacity": 0, "scale": 0.96}, {"opacity": 0, "scale": 1.0}),
    "Reveal": AnimationPreset("Reveal", "scroll", 640, EASING_TOKENS["silky_out"], ["opacity", "transform"], {"opacity": 0, "y": 22, "scale": 0.985}, {"opacity": 1, "y": 0, "scale": 1.0}, {"opacity": 1, "y": 0, "scale": 1.0}),
    "BlurIn": AnimationPreset("BlurIn", "filter", 480, EASING_TOKENS["silky_out"], ["opacity", "filter"], {"opacity": 0, "blur_px": 8}, {"opacity": 1, "blur_px": 0}, {"opacity": 1, "blur_px": 0}),
    "BlurOut": AnimationPreset("BlurOut", "filter", 340, EASING_TOKENS["ease_in_out"], ["opacity", "filter"], {"opacity": 1, "blur_px": 0}, {"opacity": 0, "blur_px": 8}, {"opacity": 0, "blur_px": 0}),
    "Stagger": AnimationPreset("Stagger", "orchestration", 340, EASING_TOKENS["silky_out"], ["opacity", "transform"], {"stagger_ms": 60}, {"max_total_ms": 360}, {"stagger_ms": 0}),
    "Parallax": AnimationPreset("Parallax", "scroll", 0, EASING_TOKENS["linear"], ["transform"], {"y_offset": -24}, {"y_offset": 24}, {"y_offset": 0}),
    "Morph": AnimationPreset("Morph", "layout", 340, EASING_TOKENS["spring"], ["transform", "border-radius"], {"layout_id": "a"}, {"layout_id": "b"}, {"instant": True}),
    "Spring": AnimationPreset("Spring", "physics", 340, EASING_TOKENS["spring"], ["transform"], {"scale": 0.985}, {"scale": 1.0}, {"scale": 1.0}),
    "Magnetic": AnimationPreset("Magnetic", "pointer", 180, EASING_TOKENS["spring"], ["transform"], {"max_pull_px": 8}, {"rest": 0}, {"max_pull_px": 0}),
    "Rotate3D": AnimationPreset("Rotate3D", "3d", 600, EASING_TOKENS["silky_out"], ["transform"], {"rotateY": 0}, {"rotateY": 180}, {"rotateY": 0}),
}


def export_motion_css() -> str:
    """Emit standardized CSS custom properties for Motion Design Tokens."""
    lines = [":root {"]
    for k, v in DURATION_TOKENS.items():
        lines.append(f"  --motion-dur-{k}: {v}ms;")
    for k, v in EASING_TOKENS.items():
        lines.append(f"  --motion-ease-{k.replace('_', '-')}: {v};")
    for k, v in STAGGER_INTERVALS_MS.items():
        lines.append(f"  --motion-stagger-{k}: {v}ms;")
    lines.append("}")
    return "\n".join(lines)
