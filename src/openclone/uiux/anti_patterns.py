"""Outdated Design Anti-Pattern Detection & Modern Standards Registry.

Identifies, evaluates, and provides actionable remediation for 28 common outdated
or generic AI design anti-patterns across color, typography, layout, interaction,
responsiveness, and visual density.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class AntiPatternCategory(str, Enum):
    COLOR_VISUAL = "color-and-visual"
    TYPOGRAPHY = "typography"
    SPACING_LAYOUT = "spacing-and-layout"
    INTERACTION_MOTION = "interaction-and-motion"
    RESPONSIVE_MOBILE = "responsive-and-mobile"
    ARCHITECTURE = "architecture-and-navigation"


class AntiPatternSeverity(str, Enum):
    INFORMATIONAL = "INFORMATIONAL"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass
class AntiPatternDefinition:
    """Canonical specification of an outdated UI/UX anti-pattern."""
    pattern_id: str
    name: str
    category: AntiPatternCategory
    severity: AntiPatternSeverity
    problem_statement: str
    why_problematic: str
    modern_alternative: str
    detection_regex: Optional[str] = None
    justified_exceptions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "name": self.name,
            "category": self.category.value,
            "severity": self.severity.value,
            "problem": self.problem_statement,
            "why_problematic": self.why_problematic,
            "modern_alternative": self.modern_alternative,
            "justified_exceptions": self.justified_exceptions,
        }


@dataclass
class AntiPatternFinding:
    """Discrete detection result from static source or CSS evaluation."""
    pattern_id: str
    pattern_name: str
    location: str
    severity: AntiPatternSeverity
    evidence: str
    why_problematic: str
    recommended_alternative: str
    correction_necessary: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pattern_id": self.pattern_id,
            "name": self.pattern_name,
            "location": self.location,
            "severity": self.severity.value,
            "evidence": self.evidence,
            "why_problematic": self.why_problematic,
            "recommended_alternative": self.recommended_alternative,
            "correction_necessary": self.correction_necessary,
        }


CANONICAL_ANTI_PATTERNS: Dict[str, AntiPatternDefinition] = {
    # 1. Color & Visual
    "AP-001": AntiPatternDefinition(
        pattern_id="AP-001",
        name="Excessive AI Gradients",
        category=AntiPatternCategory.COLOR_VISUAL,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Unmotivated multi-color gradients (especially indigo to purple/pink) spanning entire containers or background canvases.",
        why_problematic="Signifies generic AI-generated boilerplate, impairs readability, and distracts from core information hierarchy.",
        modern_alternative="Solid obsidian surface hierarchy (#050506 canvas, #111114 card) with subtle 1px specular top highlight.",
        detection_regex=r"linear-gradient\(.*(#6366f1|#a855f7|purple|indigo).*\)",
        justified_exceptions=["Branded landing page hero text gradient when explicitly required by brand guidelines."],
    ),
    "AP-002": AntiPatternDefinition(
        pattern_id="AP-002",
        name="Excessive Glassmorphism",
        category=AntiPatternCategory.COLOR_VISUAL,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Overuse of translucent panels with heavy blur (> 40px) without background tint or scrim.",
        why_problematic="Causes severe legibility degradation when dynamic content scrolls underneath; heavy GPU rendering penalty.",
        modern_alternative="Controlled glassmorphism: 16px-20px backdrop blur with 7:1 WCAG contrast background scrim and 1px border highlight.",
        detection_regex=r"backdrop-filter:\s*blur\(\s*(?:[4-9]\d|\d{3,})px\)",
        justified_exceptions=["Sticky header navigation with dark opacity tint."],
    ),
    "AP-003": AntiPatternDefinition(
        pattern_id="AP-003",
        name="Excessive Neumorphism",
        category=AntiPatternCategory.COLOR_VISUAL,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Dual soft light/dark shadows on same-color background to simulate extruded physical plastic.",
        why_problematic="Almost always fails WCAG 1.4.11 non-text contrast (< 3:1) making boundaries invisible for low-vision users.",
        modern_alternative="Crisp 1px boundary border (--border-subtle) with discrete 6-state tactile button depression.",
        detection_regex=r"box-shadow:[^;]*-?\d+px\s+-?\d+px\s+\d+px\s+#[0-9a-fA-F]+,[^;]*\d+px\s+\d+px",
        justified_exceptions=["Specialized audio hardware synthesizer or skeuomorphic plugin interfaces."],
    ),
    "AP-004": AntiPatternDefinition(
        pattern_id="AP-004",
        name="Neon Colors Without Purpose",
        category=AntiPatternCategory.COLOR_VISUAL,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Saturated neon greens, electric blues, or cyans used for large surface backgrounds or general text.",
        why_problematic="Causes eye fatigue and destroys visual hierarchy; neon must be reserved for critical active telemetry or status.",
        modern_alternative="Deep dark neutrals with small 8px glowing status telemetry dots or focused primary CTAs.",
        detection_regex=r"(?:#00ff00|#00ffff|#ff00ff)",
        justified_exceptions=["Cybersecurity terminal alert feeds or retro synthwave games."],
    ),
    "AP-005": AntiPatternDefinition(
        pattern_id="AP-005",
        name="Unnecessary Glow Effects",
        category=AntiPatternCategory.COLOR_VISUAL,
        severity=AntiPatternSeverity.LOW,
        problem_statement="Heavy neon box-shadow blurs around ordinary cards, avatars, or inactive buttons.",
        why_problematic="Creates visual noise, obscures container edges, and dilutes user focus from primary actionable controls.",
        modern_alternative="Subtle resting elevation shadow (blur 2-4px) with crisp 1px border highlight.",
        detection_regex=r"box-shadow:\s*0\s+0\s+(?:2[0-9]|[3-9]\d|\d{3,})px\s+#[0-9a-fA-F]+",
        justified_exceptions=["Active daemon ping indicator dot."],
    ),
    "AP-006": AntiPatternDefinition(
        pattern_id="AP-006",
        name="Excessive Shadows",
        category=AntiPatternCategory.COLOR_VISUAL,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Overly dark or massive drop-shadows (e.g., 0 30px 60px rgba(0,0,0,0.8)) on flat in-page cards.",
        why_problematic="Makes interfaces look muddy and heavy rather than clean, layered, and purposeful.",
        modern_alternative="Systematic 5-tier elevation scale with subtle soft ambient occlusion.",
        detection_regex=r"box-shadow:[^;]*(?:4[0-9]|[5-9]\d|\d{3,})px",
        justified_exceptions=["Floating top-level modal dialogs (Elevation 5)."],
    ),
    "AP-007": AntiPatternDefinition(
        pattern_id="AP-007",
        name="Excessive Rounded Corners",
        category=AntiPatternCategory.COLOR_VISUAL,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Enormous border-radius (e.g., rounded-3xl or 32px-48px) applied to analytical cards or data tables.",
        why_problematic="Wastes valuable screen real estate, clips corner content, and looks toy-like or juvenile.",
        modern_alternative="Controlled radius scale: 6px-8px for inputs/cards, 12px for modals, 9999px strictly for pills/avatars.",
        detection_regex=r"border-radius:\s*(?:[3-9]\d|\d{3,})px(?!;.*avatar)",
        justified_exceptions=["Full-pill status badges or circular profile avatars."],
    ),
    "AP-008": AntiPatternDefinition(
        pattern_id="AP-008",
        name="Unnecessary Borders",
        category=AntiPatternCategory.COLOR_VISUAL,
        severity=AntiPatternSeverity.LOW,
        problem_statement="Multiple heavy competing borders (2px-3px thick) boxing in every label, icon, and card.",
        why_problematic="Creates visual cage effect; modern UI uses surface tonal contrast and 1px hairlines.",
        modern_alternative="Crisp 1px subtle boundary (--border-subtle) or quiet background surface shifts.",
        detection_regex=r"border:\s*[2-9]px\s+solid",
        justified_exceptions=["High-contrast accessibility theme or active focus rings."],
    ),

    # 2. Typography
    "AP-009": AntiPatternDefinition(
        pattern_id="AP-009",
        name="Random Typography Combinations",
        category=AntiPatternCategory.TYPOGRAPHY,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Mixing 3 or more decorative, serif, and display font families on a single dashboard.",
        why_problematic="Destroys brand coherence, increases page load latency, and disrupts reading flow.",
        modern_alternative="Single versatile sans-serif (Inter / system-ui) paired with a clean monospace (JetBrains Mono) for code/telemetry.",
        justified_exceptions=["Editorial long-form journalism pairing a serif body with sans-serif headers."],
    ),
    "AP-010": AntiPatternDefinition(
        pattern_id="AP-010",
        name="Oversized Headings",
        category=AntiPatternCategory.TYPOGRAPHY,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Gigantic 72px-96px headlines on standard application dashboards.",
        why_problematic="Pushes functional tools below the fold and creates absurd whitespace imbalance.",
        modern_alternative="Major Third modular scale: 32px for H1, 24px for H2, 48px max for marketing landing heroes.",
        detection_regex=r"font-size:\s*(?:[6-9]\d|\d{3,})px",
        justified_exceptions=["Single-word creative marketing landing hero on 4K display."],
    ),
    "AP-011": AntiPatternDefinition(
        pattern_id="AP-011",
        name="Unnecessary Uppercase Text",
        category=AntiPatternCategory.TYPOGRAPHY,
        severity=AntiPatternSeverity.LOW,
        problem_statement="Paragraphs, long button labels, or full table headers rendered in all-caps.",
        why_problematic="Significantly slows reading comprehension speed and feels like shouting.",
        modern_alternative="Reserve uppercase strictly for short category overlines (1-2 words) with letter-spacing +0.05em.",
        detection_regex=r"text-transform:\s*uppercase",
        justified_exceptions=["Short status badges (e.g., ACTIVE, PENDING) or 1-word kickers."],
    ),
    "AP-012": AntiPatternDefinition(
        pattern_id="AP-012",
        name="Poor Text Contrast",
        category=AntiPatternCategory.TYPOGRAPHY,
        severity=AntiPatternSeverity.CRITICAL,
        problem_statement="Light gray text on white background or dark gray text on black background (< 4.5:1).",
        why_problematic="Direct WCAG 1.4.3 violation; renders information completely illegible for users under sunlight or with visual impairments.",
        modern_alternative="Enforce 7:1 contrast for primary obsidian text (#FAFAFA on #050506) and 4.5:1 minimum for secondary copy.",
        justified_exceptions=["Disabled inactive form elements (WCAG incidental exception)."],
    ),
    "AP-013": AntiPatternDefinition(
        pattern_id="AP-013",
        name="Poor Visual Hierarchy",
        category=AntiPatternCategory.TYPOGRAPHY,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="All text elements having identical font-size, color, and weight with no discernible focal point.",
        why_problematic="Forces user to scan every word sequentially; increases cognitive fatigue.",
        modern_alternative="Distinct visual tiers: bold headline, muted secondary lead, subtle captions, tabular numerics.",
        justified_exceptions=[],
    ),

    # 3. Spacing & Layout
    "AP-014": AntiPatternDefinition(
        pattern_id="AP-014",
        name="Inconsistent Spacing",
        category=AntiPatternCategory.SPACING_LAYOUT,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Using arbitrary random spacing values (e.g., 7px, 13px, 19px, 23px) across sibling components.",
        why_problematic="Creates subtle cognitive unease and ragged visual alignment.",
        modern_alternative="Strict adherence to canonical 22-step scale (4, 8, 12, 16, 20, 24, 32, 48px).",
        justified_exceptions=["Optical micro-alignment of optical icons."],
    ),
    "AP-015": AntiPatternDefinition(
        pattern_id="AP-015",
        name="Random Component Dimensions",
        category=AntiPatternCategory.SPACING_LAYOUT,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Buttons and inputs having disparate heights (e.g., button 37px next to input 41px).",
        why_problematic="Looks sloppy and disjointed in forms and filter bars.",
        modern_alternative="Strict dimension matrix: sm=28px, md=36px, lg=44px, xl=52px shared by all inline controls.",
        justified_exceptions=[],
    ),
    "AP-016": AntiPatternDefinition(
        pattern_id="AP-016",
        name="Excessive Nested Cards",
        category=AntiPatternCategory.SPACING_LAYOUT,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Cards nested inside cards inside cards (Matryoshka doll syndrome).",
        why_problematic="Suffocates content, adds redundant borders, and creates visual clutter.",
        modern_alternative="Single surface card container with borderless row dividers or spatial separation.",
        justified_exceptions=["Master-detail breakdown inside an expandable table row."],
    ),
    "AP-017": AntiPatternDefinition(
        pattern_id="AP-017",
        name="Generic Dashboard Templates",
        category=AntiPatternCategory.SPACING_LAYOUT,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Forcing every application into 4 identical metric cards and a huge fake line chart.",
        why_problematic="Irrelevant to the actual product domain (e.g., a dev tool forced into e-commerce revenue templates).",
        modern_alternative="Context-driven layout: command terminal for AI swarms, high-density data grid for compliance, interactive timeline for operations.",
        justified_exceptions=[],
    ),
    "AP-018": AntiPatternDefinition(
        pattern_id="AP-018",
        name="Repetitive Card Layouts",
        category=AntiPatternCategory.SPACING_LAYOUT,
        severity=AntiPatternSeverity.LOW,
        problem_statement="Grid of 12 identical square cards with identical icon, title, description, and button.",
        why_problematic="Creates sensory monotony and fails to prioritize high-value actions.",
        modern_alternative="Bento Grid layout with variable column spans (1x1, 2x1, 2x2) reflecting feature importance.",
        justified_exceptions=["Homogeneous catalog product grids."],
    ),
    "AP-019": AntiPatternDefinition(
        pattern_id="AP-019",
        name="Unbalanced Whitespace & Dead Left/Right Gaps",
        category=AntiPatternCategory.SPACING_LAYOUT,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Giant dead left/right side gutters from narrow centered AI boxes (max-w-3xl/4xl/5xl mx-auto) or asymmetric left/right edges.",
        why_problematic="Leaves awkward empty horizontal gaps on wide viewports and makes interfaces look templated and unfinished.",
        modern_alternative="Edge-aligned full-width containers (w-full) with symmetric inline gutters (px-4 sm:px-6 lg:px-8) and equal left/right content edges.",
        detection_regex=r"mx-auto\s+max-w-(?:xs|sm|md|lg|xl|2xl|3xl|4xl|5xl)\b|max-w-(?:xs|sm|md|lg|xl|2xl|3xl|4xl|5xl)\s+mx-auto\b",
        justified_exceptions=["Standalone auth modal dialogs or single-column long-form reading articles (65ch)."],
    ),

    # 4. Interaction & Motion
    "AP-020": AntiPatternDefinition(
        pattern_id="AP-020",
        name="Unnecessary Animations",
        category=AntiPatternCategory.INTERACTION_MOTION,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Continuous ambient spinning badges, bouncing icons, or 500ms slow hover transitions.",
        why_problematic="Causes nausea, wastes battery, introduces perceived operational latency, and feels unprofessional.",
        modern_alternative="60fps instant micro-interactions: 100-140ms snappy spring feedback, zero gratuitous ambient movement.",
        detection_regex=r"animation:\s*[^;]*(?:infinite|spin|bounce|wobble)",
        justified_exceptions=["Loading spinner while asynchronous task is actively running."],
    ),
    "AP-021": AntiPatternDefinition(
        pattern_id="AP-021",
        name="Compositor Violations (Layout Thrashing)",
        category=AntiPatternCategory.INTERACTION_MOTION,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Animating width, height, top, left, margin, or padding in transitions.",
        why_problematic="Forces browser reflow and repaint on every frame, dropping frame rates below 60fps.",
        modern_alternative="Compositor Invariant: Animate strictly 'transform' and 'opacity'.",
        detection_regex=r"transition:\s*[^;]*(?:width|height|top|left|margin|padding)",
        justified_exceptions=[],
    ),
    "AP-022": AntiPatternDefinition(
        pattern_id="AP-022",
        name="Unnecessary Scrolling Effects (Scroll-Jacking)",
        category=AntiPatternCategory.INTERACTION_MOTION,
        severity=AntiPatternSeverity.CRITICAL,
        problem_statement="Overriding native browser scrolling with sluggish JavaScript smoothing or forced section snaps.",
        why_problematic="Severely degrades user agency, breaks trackpad ergonomics, and induces nausea.",
        modern_alternative="Native smooth scrolling with standard CSS scroll-behavior and sticky headers.",
        justified_exceptions=[],
    ),
    "AP-023": AntiPatternDefinition(
        pattern_id="AP-023",
        name="Unnecessary Modal Overuse",
        category=AntiPatternCategory.INTERACTION_MOTION,
        severity=AntiPatternSeverity.MEDIUM,
        problem_statement="Opening pop-up modals for trivial non-critical actions (e.g., viewing an info label).",
        why_problematic="Disrupts user context and requires extra clicks to close.",
        modern_alternative="Inline progressive disclosure, expandable accordion, or flyout side sheet.",
        justified_exceptions=["Destructive deletions or high-security confirmation gates."],
    ),

    # 5. Responsive & Mobile
    "AP-024": AntiPatternDefinition(
        pattern_id="AP-024",
        name="Poor Mobile Touch Targets",
        category=AntiPatternCategory.RESPONSIVE_MOBILE,
        severity=AntiPatternSeverity.CRITICAL,
        problem_statement="Clickable buttons or links smaller than 44x44px on mobile viewports.",
        why_problematic="Violates WCAG 2.5.5; causes frustrating miss-taps on mobile touchscreen devices.",
        modern_alternative="Ensure all touchable targets have a minimum 48x48px invisible bounding box.",
        justified_exceptions=["Inline hyperlinks inside flowing editorial text."],
    ),
    "AP-025": AntiPatternDefinition(
        pattern_id="AP-025",
        name="Unnecessary Horizontal Scrolling",
        category=AntiPatternCategory.RESPONSIVE_MOBILE,
        severity=AntiPatternSeverity.CRITICAL,
        problem_statement="Entire page or large containers spilling out past the mobile screen width (390px).",
        why_problematic="Disastrous mobile experience; forces clumsy two-dimensional panning.",
        modern_alternative="Wrap flex items (`flex-wrap: wrap`), use fluid widths (`max-w-full`), and scroll only targeted tables.",
        detection_regex=r"width:\s*(?:[8-9]\d{2}|\d{4,})px(?!;.*min-width)",
        justified_exceptions=["Dense data tables with horizontal column scroll rail."],
    ),
    "AP-026": AntiPatternDefinition(
        pattern_id="AP-026",
        name="Poor Mobile Layouts (Direct Desktop Shrunk)",
        category=AntiPatternCategory.RESPONSIVE_MOBILE,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Shrinking desktop 4-column tables directly onto mobile without responsive restructuring.",
        why_problematic="Unreadable microscopic text and unclickable controls.",
        modern_alternative="Transform desktop rows into mobile summary cards or sticky bottom sheets.",
        justified_exceptions=[],
    ),

    # 6. Architecture & Navigation
    "AP-027": AntiPatternDefinition(
        pattern_id="AP-027",
        name="Inconsistent Navigation",
        category=AntiPatternCategory.ARCHITECTURE,
        severity=AntiPatternSeverity.HIGH,
        problem_statement="Changing navigation position, order, or labels across different views within the same app.",
        why_problematic="Destroys user spatial memory and forces relearning navigation on every click.",
        modern_alternative="Persistent global layout shell with consistent topbar and sidebar rail.",
        justified_exceptions=[],
    ),
    "AP-028": AntiPatternDefinition(
        pattern_id="AP-028",
        name="Inconsistent Iconography",
        category=AntiPatternCategory.ARCHITECTURE,
        severity=AntiPatternSeverity.LOW,
        problem_statement="Mixing filled 3D cartoon icons, thin line icons, and solid glyphs from 4 disparate libraries.",
        why_problematic="Looks uncoordinated and amateurish.",
        modern_alternative="Single unified vector icon family (e.g., Lucide outline, 1.75px stroke-width) throughout.",
        justified_exceptions=[],
    ),
}


class AntiPatternScanner:
    """Scans code, CSS, and Markdown specifications to detect the 28 anti-patterns."""

    def __init__(self, patterns: Optional[Dict[str, AntiPatternDefinition]] = None):
        self.patterns = patterns or CANONICAL_ANTI_PATTERNS

    def scan_content(self, text: str, location: str = "source") -> List[AntiPatternFinding]:
        findings: List[AntiPatternFinding] = []

        for p_id, defn in self.patterns.items():
            if defn.detection_regex:
                matches = re.finditer(defn.detection_regex, text, re.IGNORECASE)
                for m in matches:
                    snippet = m.group(0)[:60]
                    findings.append(AntiPatternFinding(
                        pattern_id=p_id,
                        pattern_name=defn.name,
                        location=f"{location} (matched: {snippet})",
                        severity=defn.severity,
                        evidence=f"Matched regex pattern '{defn.detection_regex}' -> '{snippet}'",
                        why_problematic=defn.why_problematic,
                        recommended_alternative=defn.modern_alternative,
                        correction_necessary=defn.severity in [AntiPatternSeverity.HIGH, AntiPatternSeverity.CRITICAL],
                    ))

        return findings
