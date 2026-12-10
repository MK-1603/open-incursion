"""Specialized UI/UX Auditors (Color, Typography, Spacing, Icon, Button, Navigation, Floorplan)
with Prompt-Driven Skill Selection, Context Engineering, and Feedback Loop Integration.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
import re
import time
from typing import Any, Dict, List, Optional

from src.openclone.evolution.engine import EvolutionEngine
from src.openclone.harness.context_manager import ContextManager
from src.openclone.uiux.color_intelligence import ColorIntelligenceSystem


@dataclass
class AuditorReport:
    auditor_id: str
    agent_id: str
    passed: bool
    score: float
    checks_passed: List[str] = field(default_factory=list)
    issues: List[str] = field(default_factory=list)
    latency_ms: float = 0.0
    findings: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


_CHECK_TO_CATALOG_ID = {
    "missing-overflow-x-guard": "L1",
    "header-nav-h-mismatch": "L10",
    "unguarded-hover-media": "L11",
    "wcag-main-landmark": "A1",
    "wcag-html-lang": "A1",
    "focus-visible-missing": "A2",
    "outline-suppressed": "A2",
    "clickable-div-span": "A10",
    "img-missing-alt": "A13",
    "zoom-disabled-meta": "A14",
    "wcag-257-dragging": "A15",
    "missing-forced-colors": "A21",
    "missing-reduced-motion": "A22",
    "img-missing-dimensions": "P1",
    "render-blocking-script": "P1",
    "missing-aria-live": "S1",
    "unlabeled-form-control": "F1",
    "missing-prepaint-theme-init": "T1",
    "missing-color-scheme": "T2",
    "apca-body-contrast": "T3",
    "directional-css-only": "I1",
    "unsafe-target-blank": "X1",
    "ai-ui-unsanitized-html": "X2",
    "ai-slop-purple-gradient": "G1",
    "placeholder-copy-detected": "G1",
}


def _finding(
    rule: str,
    severity: str,
    selector: str,
    evidence: str,
    fix: str,
    wcag_ref: str = "",
    conflict_type: str = "",
) -> Dict[str, Any]:
    item = {
        "rule_id": _CHECK_TO_CATALOG_ID.get(rule, rule),
        "rule": rule,
        "severity": severity,
        "selector": selector,
        "evidence": evidence,
        "fix": fix,
        "wcag_ref": wcag_ref,
    }
    if conflict_type:
        item["conflict_type"] = conflict_type
    return item


def _build_report(
    auditor_id: str,
    agent_id: str,
    t0: float,
    checks: List[str],
    findings: List[Dict[str, Any]],
) -> AuditorReport:
    issues = [f"[{f['severity'].upper()}] {f['rule']}: {f['evidence']}" for f in findings]
    total = max(1, len(checks) + len(findings))
    return AuditorReport(
        auditor_id=auditor_id,
        agent_id=agent_id,
        passed=len(findings) == 0,
        score=round(100.0 * len(checks) / total, 1),
        checks_passed=checks,
        issues=issues,
        latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        findings=findings,
    )


class ColorAuditor:
    auditor_id = "color-auditor"
    agent_id = "color-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        res = ColorIntelligenceSystem.audit_css_colors(css_text)
        checks: List[str] = []
        issues: List[str] = []
        if res["theme_blocks_audited"] > 0:
            checks.append(f"audited_{res['theme_blocks_audited']}_themes")
        else:
            issues.append("No semantic theme blocks (:root / [data-theme]) found")
        if res["passed"]:
            checks.append("wcag_2_2_aa_contrast_pass")
        else:
            issues.append("One or more theme contrast pairs failed WCAG 2.2 AA (>= 4.5:1)")
        if re.search(r'style="[^"]*(?:background|color)\s*:\s*#[0-9a-fA-F]{3,8}', html_text, flags=re.I):
            issues.append("Hardcoded inline hex color/background in HTML risks unreadable text across themes")
        else:
            checks.append("theme_aware_html_text_surfaces")
        return AuditorReport(
            auditor_id=cls.auditor_id,
            agent_id=cls.agent_id,
            passed=len(issues) == 0,
            score=100.0 if not issues else 50.0,
            checks_passed=checks,
            issues=issues,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class TypographyAuditor:
    auditor_id = "typography-auditor"
    agent_id = "typography-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks: List[str] = []
        issues: List[str] = []
        if "clamp(" in css_text:
            checks.append("fluid_clamp_scale")
        else:
            issues.append("Missing fluid clamp() typography scale")
        if "tabular-nums" in css_text:
            checks.append("tabular_nums_enforced")
        else:
            issues.append("Missing tabular-nums for numeric KPIs/tables")
        if "ch;" in css_text or "max-width:" in css_text:
            checks.append("readable_prose_measure")
        else:
            issues.append("Missing max-width prose measure constraint")
        if "<h1" in html_text.lower() or not html_text:
            checks.append("heading_hierarchy_present")
        else:
            issues.append("Missing primary <h1> heading in HTML")
        return AuditorReport(
            auditor_id=cls.auditor_id,
            agent_id=cls.agent_id,
            passed=len(issues) == 0,
            score=round(100.0 * len(checks) / max(1, len(checks) + len(issues)), 1),
            checks_passed=checks,
            issues=issues,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class SpacingAuditor:
    auditor_id = "spacing-auditor"
    agent_id = "spacing-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks: List[str] = []
        issues: List[str] = []
        if "--gutter" in css_text or "padding-inline" in css_text:
            checks.append("symmetric_inline_gutters")
        else:
            issues.append("Missing symmetric inline gutters (--gutter / padding-inline)")
        if "gap:" in css_text:
            checks.append("explicit_grid_flex_gaps")
        else:
            issues.append("Missing explicit gap tokens in grid/flex layouts")
        if re.search(r"\bpl-\d+\s+pr-\d+\b", html_text):
            issues.append("Asymmetric left/right padding detected in HTML")
        else:
            checks.append("zero_asymmetric_left_right_drift")
        return AuditorReport(
            auditor_id=cls.auditor_id,
            agent_id=cls.agent_id,
            passed=len(issues) == 0,
            score=round(100.0 * len(checks) / max(1, len(checks) + len(issues)), 1),
            checks_passed=checks,
            issues=issues,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class IconAuditor:
    auditor_id = "icon-auditor"
    agent_id = "icon-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks: List[str] = []
        issues: List[str] = []
        svgs = re.findall(r"<svg\b[^>]*>", html_text, flags=re.I)
        if not svgs:
            checks.append("no_unaccessible_inline_svgs")
        else:
            unlabeled = [
                s for s in svgs
                if 'aria-hidden="true"' not in s and 'aria-label=' not in s and 'role="img"' not in s
            ]
            if unlabeled:
                issues.append(f"{len(unlabeled)} inline <svg> element(s) missing aria-hidden or aria-label")
            else:
                checks.append("all_svgs_accessible")
            missing_vb = [s for s in svgs if "viewBox" not in s and "viewbox" not in s]
            if missing_vb:
                issues.append(f"{len(missing_vb)} inline <svg> element(s) missing viewBox")
            else:
                checks.append("all_svgs_have_viewBox")
            svg_blocks = re.findall(r"<svg\b.*?</svg>", html_text, flags=re.I | re.S)
            hardcoded_svg_hex = [b for b in svg_blocks if re.search(r'(?:fill|stroke)\s*=\s*"#[0-9a-fA-F]{3,8}"', b)]
            if hardcoded_svg_hex:
                issues.append(f"{len(hardcoded_svg_hex)} inline <svg> asset(s) use hardcoded hex colors instead of theme tokens")
            else:
                checks.append("all_svgs_theme_aware")
        return AuditorReport(
            auditor_id=cls.auditor_id,
            agent_id=cls.agent_id,
            passed=len(issues) == 0,
            score=100.0 if not issues else 50.0,
            checks_passed=checks,
            issues=issues,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class ButtonAuditor:
    auditor_id = "button-auditor"
    agent_id = "button-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks: List[str] = []
        issues: List[str] = []
        if "min-height: 44px" in css_text:
            checks.append("touch_target_44px_min")
        else:
            issues.append("Button/control touch target missing min-height: 44px")
        if ":focus-visible" in css_text:
            checks.append("keyboard_focus_visible_ring")
        else:
            issues.append("Missing :focus-visible keyboard focus ring")
        if "prefers-reduced-motion" in css_text:
            checks.append("reduced_motion_respected")
        else:
            issues.append("Missing prefers-reduced-motion fallback for button transitions")
        if re.search(r"\.btn[^}]*:hover\s*\{[^}]*#[0-9a-fA-F]{3,8}", css_text):
            issues.append("Hardcoded hex color in :hover rule risks unreadable button text across themes")
        else:
            checks.append("theme_aware_button_hover_contrast")
        return AuditorReport(
            auditor_id=cls.auditor_id,
            agent_id=cls.agent_id,
            passed=len(issues) == 0,
            score=round(100.0 * len(checks) / max(1, len(checks) + len(issues)), 1),
            checks_passed=checks,
            issues=issues,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class NavigationAuditor:
    auditor_id = "navigation-auditor"
    agent_id = "navigation-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks: List[str] = []
        issues: List[str] = []
        lower = html_text.lower()
        for tag in ("<header", "<nav", "<main", "<footer"):
            if tag in lower:
                checks.append(f"landmark_{tag.lstrip('<')}")
            else:
                issues.append(f"Missing semantic landmark {tag}>")
        if "aria-label=" in lower:
            checks.append("nav_aria_label_present")
        else:
            issues.append("Navigation missing aria-label attribute")
        return AuditorReport(
            auditor_id=cls.auditor_id,
            agent_id=cls.agent_id,
            passed=len(issues) == 0,
            score=round(100.0 * len(checks) / max(1, len(checks) + len(issues)), 1),
            checks_passed=checks,
            issues=issues,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class FloorplanAuditor:
    auditor_id = "floorplan-auditor"
    agent_id = "floorplan-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks: List[str] = []
        issues: List[str] = []
        if "repeat(12" in css_text and "grid-12" in css_text:
            checks.append("12_column_spatial_grid")
        else:
            issues.append("Missing 12-column spatial grid (.grid-12)")
        if "@media (max-width:" in css_text:
            checks.append("responsive_breakpoint_stack")
        else:
            issues.append("Missing responsive @media breakpoint collapse rule")
        if "w-full" in html_text or "width: 100%" in css_text:
            checks.append("full_width_canvas_layout")
        else:
            issues.append("Missing full-width canvas rule")
        if "overflow-x: clip" in css_text or "overflow-x: hidden" in css_text:
            checks.append("zero_horizontal_overflow_guard")
        else:
            issues.append("Missing overflow-x: clip/hidden right-edge whitespace guard")
        if "100dvh" in css_text or "100vh" in css_text:
            checks.append("full_viewport_hero_section")
        else:
            issues.append("Missing full-viewport hero height (100dvh / 100vh)")
        return AuditorReport(
            auditor_id=cls.auditor_id,
            agent_id=cls.agent_id,
            passed=len(issues) == 0,
            score=round(100.0 * len(checks) / max(1, len(checks) + len(issues)), 1),
            checks_passed=checks,
            issues=issues,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class MotionAnd3DAuditor:
    auditor_id = "motion-3d-auditor"
    agent_id = "motion-3d-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks: List[str] = []
        issues: List[str] = []
        if "perspective:" in css_text or "preserve-3d" in css_text:
            checks.append("gpu_3d_perspective_stage")
        else:
            issues.append("Missing 3D perspective / preserve-3d stage")
        if "@keyframes" in css_text and "ui-skeleton" in css_text:
            checks.append("loading_shimmer_animation")
        else:
            issues.append("Missing @keyframes loading shimmer animation")
        if "prefers-reduced-motion" in css_text:
            checks.append("reduced_motion_fallback_present")
        else:
            issues.append("Missing @media (prefers-reduced-motion: reduce) fallback")
        return AuditorReport(
            auditor_id=cls.auditor_id,
            agent_id=cls.agent_id,
            passed=len(issues) == 0,
            score=round(100.0 * len(checks) / max(1, len(checks) + len(issues)), 1),
            checks_passed=checks,
            issues=issues,
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )


class WCAG22Auditor:
    auditor_id = "wcag22-auditor"
    agent_id = "wcag22-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        h = html_text.lower()
        if "<main" in h:
            checks.append("main_landmark_present")
        else:
            findings.append(_finding("wcag-main-landmark", "critical", "main", "Missing <main> landmark", "Wrap primary page content in <main>.", "WCAG 1.3.1"))
        if "<html" in h and "lang=" in h:
            checks.append("html_lang_declared")
        elif "<html" in h:
            findings.append(_finding("wcag-html-lang", "critical", "html", "Missing lang attribute on <html>", "Add lang='en' (or document locale) to <html>.", "WCAG 3.1.1"))
        if 'draggable="true"' in h and ("aria-label=\"move" not in h and "reorder" not in h and "move up" not in h):
            findings.append(_finding("wcag-257-dragging", "high", "[draggable='true']", "Draggable element without visible single-pointer reorder buttons", "Provide Move Up / Move Down buttons for WCAG 2.2 SC 2.5.7.", "WCAG 2.2 SC 2.5.7"))
        else:
            checks.append("dragging_alternative_satisfied")
        if "skip" in h and ("#main" in h or "skip-link" in h):
            checks.append("skip_link_present")
        else:
            findings.append(_finding("wcag-skip-link", "medium", "body > a", "Missing skip-to-content link", "Add a keyboard-focusable skip link targeting #main.", "WCAG 2.4.1"))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class ContrastAPCAAuditor:
    auditor_id = "contrast-apca-auditor"
    agent_id = "contrast-apca-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        bg_m = re.search(r"--bg-(?:primary|canvas)\s*:\s*(#[0-9a-fA-F]{3,6})", css_text)
        fg_m = re.search(r"--text-primary\s*:\s*(#[0-9a-fA-F]{3,6})", css_text)
        if bg_m and fg_m:
            lc = abs(ColorIntelligenceSystem.apca_contrast(fg_m.group(1), bg_m.group(1)))
            if lc >= 60.0:
                checks.append(f"apca_lc_{lc}")
            else:
                findings.append(_finding("apca-body-contrast", "high", ":root", f"APCA |Lc|={lc} below 60 for --text-primary on --bg-primary", "Increase lightness separation between --text-primary and --bg-primary.", "APCA Lc>=60"))
        else:
            checks.append("apca_deferred_no_root_hex")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class FocusKeyboardAuditor:
    auditor_id = "focus-keyboard-auditor"
    agent_id = "focus-keyboard-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if ":focus-visible" in css_text or ":focus" in css_text:
            checks.append("focus_ring_defined")
        else:
            findings.append(_finding("focus-visible-missing", "critical", ":focus-visible", "No :focus-visible or :focus style defined", "Define a high-contrast 2px outline on :focus-visible.", "WCAG 2.4.7"))
        if re.search(r"outline\s*:\s*(?:none|0)\b", css_text) and ":focus-visible" not in css_text:
            findings.append(_finding("outline-suppressed", "critical", "*", "outline: none/0 used without :focus-visible replacement", "Replace outline: none with a visible :focus-visible ring.", "WCAG 2.4.7"))
        if re.search(r'tabindex\s*=\s*["\']?[1-9]\d*', html_text, re.I):
            findings.append(_finding("positive-tabindex", "high", "[tabindex]", "Positive tabindex (>0) disrupts natural DOM tab order", "Use tabindex='0' or native semantic controls instead.", "WCAG 2.4.3"))
        else:
            checks.append("natural_tab_order")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class SemanticsAriaAuditor:
    auditor_id = "semantics-aria-auditor"
    agent_id = "semantics-aria-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if re.search(r"<(?:div|span)\b[^>]*\bonclick\s*=", html_text, re.I):
            findings.append(_finding("clickable-div-span", "critical", "div[onclick], span[onclick]", "Non-semantic <div> or <span> used as interactive click target", "Use native <button type='button'> or <a href='...'>.", "WCAG 4.1.2"))
        else:
            checks.append("semantic_interactive_elements")
        imgs = re.findall(r"<img\b([^>]*)>", html_text, re.I)
        missing_alt = [i for i in imgs if "alt=" not in i.lower()]
        if missing_alt:
            findings.append(_finding("img-missing-alt", "critical", "img", f"{len(missing_alt)} <img> element(s) missing alt attribute", "Add descriptive alt='...' or alt='' for decorative images.", "WCAG 1.1.1"))
        else:
            checks.append("images_have_alt")
        headings = [int(h) for h in re.findall(r"<h([1-6])\b", html_text, re.I)]
        if headings:
            if 1 not in headings:
                findings.append(_finding("missing-h1", "high", "h1", "Document has headings but no <h1>", "Provide a single primary <h1> heading.", "WCAG 1.3.1"))
            skipped = any(headings[i] - headings[i - 1] > 1 for i in range(1, len(headings)))
            if skipped:
                findings.append(_finding("skipped-heading-level", "medium", "h1..h6", f"Skipped heading level in sequence {headings}", "Ensure heading levels increment sequentially (h1 -> h2 -> h3).", "WCAG 1.3.1"))
            else:
                checks.append("heading_hierarchy_valid")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class MotionSafetyAuditor:
    auditor_id = "motion-safety-auditor"
    agent_id = "motion-safety-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        kf_blocks = re.findall(r"@keyframes\s+[^{]+\{([\s\S]*?\}\s*\})", css_text)
        bad_kf = any(re.search(r"\b(?:width|height|top|left|margin)\s*:", blk) for blk in kf_blocks)
        if bad_kf:
            findings.append(_finding("layout-thrashing-keyframe", "high", "@keyframes", "Keyframe animates layout properties (width/height/top/left/margin)", "Animate compositor-only transform and opacity.", "CWV CLS / GPU"))
        else:
            checks.append("compositor_only_keyframes")
        if "prefers-reduced-motion" in css_text:
            checks.append("reduced_motion_guarded")
        else:
            findings.append(_finding("missing-reduced-motion", "high", "@media (prefers-reduced-motion)", "Missing prefers-reduced-motion: reduce media query", "Disable non-essential animations inside @media (prefers-reduced-motion: reduce).", "WCAG 2.3.3"))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class PerformanceCWVAuditor:
    auditor_id = "performance-cwv-auditor"
    agent_id = "performance-cwv-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        imgs = re.findall(r"<img\b([^>]*)>", html_text, re.I)
        unsized = [i for i in imgs if "width=" not in i.lower() or "height=" not in i.lower()]
        if unsized:
            findings.append(_finding("img-missing-dimensions", "high", "img", f"{len(unsized)} <img> missing explicit width/height attributes", "Set width and height on <img> to prevent CLS.", "CWV CLS<0.1"))
        else:
            checks.append("images_sized_for_cls")
        blocking_scripts = re.findall(r"<script\b([^>]*\bsrc=[^>]*)>", html_text, re.I)
        bad_scripts = [s for s in blocking_scripts if "defer" not in s.lower() and "async" not in s.lower() and 'type="module"' not in s.lower()]
        if bad_scripts:
            findings.append(_finding("render-blocking-script", "high", "script[src]", f"{len(bad_scripts)} render-blocking <script src> without defer/async/module", "Add defer, async, or type='module' to external scripts.", "CWV LCP<2.5s"))
        else:
            checks.append("non_blocking_scripts")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class ResponsiveZoomAuditor:
    auditor_id = "responsive-zoom-auditor"
    agent_id = "responsive-zoom-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if "overflow-x: clip" in css_text or "overflow-x: hidden" in css_text:
            checks.append("overflow_x_guarded")
        else:
            findings.append(_finding("missing-overflow-x-guard", "high", "html, body", "Missing overflow-x: clip on root container", "Add width: 100%; overflow-x: clip; to html, body.", "WCAG 1.4.10 Reflow"))
        if "--gutter" in css_text or "clamp(" in css_text:
            checks.append("fluid_gutter_or_clamp")
        else:
            findings.append(_finding("missing-fluid-gutter", "medium", ":root", "Missing --gutter or fluid clamp() sizing", "Define --gutter: clamp(16px, 3vw, 48px) and apply padding-inline: var(--gutter).", "WCAG 1.4.10"))
        if "<meta" in html_text.lower() and "user-scalable=no" in html_text.lower():
            findings.append(_finding("zoom-disabled-meta", "critical", "meta[name='viewport']", "user-scalable=no blocks 200%/400% zoom", "Remove user-scalable=no from viewport meta tag.", "WCAG 1.4.4 / 1.4.10"))
        else:
            checks.append("pinch_zoom_enabled")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class UIStatesAuditor:
    auditor_id = "ui-states-auditor"
    agent_id = "ui-states-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if "ui-skeleton" in css_text or "aria-busy" in html_text.lower():
            checks.append("loading_state_supported")
        else:
            findings.append(_finding("missing-loading-state", "medium", ".ui-skeleton", "No .ui-skeleton or aria-busy loading state found", "Provide layout-preserving .ui-skeleton or aria-busy='true' state.", "UX States"))
        if "aria-live" in html_text.lower() or 'role="status"' in html_text.lower() or 'role="alert"' in html_text.lower():
            checks.append("aria_live_region_present")
        else:
            findings.append(_finding("missing-aria-live", "medium", "[aria-live]", "No aria-live / role='status' / role='alert' feedback region", "Add an aria-live='polite' status region for async mutations.", "WCAG 4.1.3"))
        if "data-theme" in html_text.lower() or "data-theme" in css_text.lower():
            head_m = re.search(r"<head\b[^>]*>([\s\S]*?)</head>", html_text, re.I)
            head_txt = head_m.group(1) if head_m else ""
            if "data-theme" in head_txt or "dataset.theme" in head_txt or 'setAttribute("data-theme"' in head_txt or "setAttribute('data-theme'" in head_txt:
                checks.append("prepaint_theme_init_present")
            else:
                findings.append(_finding("missing-prepaint-theme-init", "moderate", "head > script", "data-theme used without pre-paint inline <script> in <head>", "Add inline synchronous pre-paint script in <head> to prevent theme flash (FOUC).", ""))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class FormsAuditor:
    auditor_id = "forms-auditor"
    agent_id = "forms-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        controls = re.findall(r"<(input|select|textarea)\b([^>]*)>", html_text, re.I)
        unlabeled = 0
        for tag, attrs in controls:
            al = attrs.lower()
            if tag.lower() == "input" and re.search(r'type\s*=\s*["\']?(?:hidden|submit|button|reset)', al):
                continue
            has_aria = "aria-label=" in al or "aria-labelledby=" in al
            id_m = re.search(r'\bid\s*=\s*["\']([^"\']+)["\']', attrs, re.I)
            has_for = bool(id_m and re.search(rf'<label\b[^>]*\bfor\s*=\s*["\']{re.escape(id_m.group(1))}["\']', html_text, re.I))
            if not (has_aria or has_for):
                unlabeled += 1
        if unlabeled > 0:
            findings.append(_finding("unlabeled-form-control", "critical", "input, select, textarea", f"{unlabeled} form control(s) lack <label for> or aria-label", "Associate every form input with a visible <label for='...'> or aria-label.", "WCAG 1.3.1 / 3.3.2"))
        else:
            checks.append("form_controls_labeled")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class I18nRTLAuditor:
    auditor_id = "i18n-rtl-auditor"
    agent_id = "i18n-rtl-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if "padding-inline" in css_text or "margin-inline" in css_text or "inset-inline" in css_text:
            checks.append("logical_css_properties_used")
        else:
            findings.append(_finding("directional-css-only", "low", "*", "No CSS logical properties (padding-inline/margin-inline) used", "Use logical properties for RTL readiness.", "i18n/RTL"))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class ContentUXWritingAuditor:
    auditor_id = "content-ux-writing-auditor"
    agent_id = "content-ux-writing-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        slop = re.findall(r"\b(?:lorem ipsum|click here|placeholder text|coming soon|tbd)\b", html_text, re.I)
        if slop:
            findings.append(_finding("placeholder-copy-detected", "high", "body", f"Generic placeholder copy found: {', '.join(sorted(set(slop)))}", "Replace placeholder text with authentic domain-specific microcopy.", "UX Writing"))
        else:
            checks.append("authentic_domain_copy")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class NielsenHeuristicsAuditor:
    auditor_id = "nielsen-heuristics-auditor"
    agent_id = "nielsen-heuristics-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if "<nav" in html_text.lower() or "breadcrumb" in html_text.lower():
            checks.append("navigation_orientation_present")
        else:
            findings.append(_finding("heuristic-navigation-missing", "medium", "nav", "No <nav> or breadcrumb orientation landmark", "Add consistent <nav> or breadcrumb trail for user control & freedom.", "Nielsen #3/#4"))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class CognitiveLoadAuditor:
    auditor_id = "cognitive-load-auditor"
    agent_id = "cognitive-load-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        nav_m = re.search(r"<nav\b[^>]*>([\s\S]*?)</nav>", html_text, re.I)
        if nav_m:
            links = len(re.findall(r"<a\b", nav_m.group(1), re.I))
            if links <= 8:
                checks.append(f"nav_links_bounded_{links}")
            else:
                findings.append(_finding("nav-choice-overload", "medium", "nav a", f"{links} top-level nav links exceed 8-item cognitive budget", "Group secondary links into menus or footer.", "Hick's Law"))
        else:
            checks.append("no_overloaded_nav")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class TrustConversionAuditor:
    auditor_id = "trust-conversion-auditor"
    agent_id = "trust-conversion-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        h = html_text.lower()
        if "<footer" in h or "contact" in h or "privacy" in h:
            checks.append("trust_footer_present")
        else:
            findings.append(_finding("missing-trust-footer", "low", "footer", "No <footer>, contact, or institutional trust signal found", "Include a structured <footer> with contact/legal trust links.", "Trust"))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class AntiTemplateAuditor:
    auditor_id = "anti-template-auditor"
    agent_id = "anti-template-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if re.search(r"linear-gradient\([^)]*(?:#a855f7|#ec4899|purple|fuchsia|magenta)", css_text, re.I):
            findings.append(_finding("ai-slop-purple-gradient", "high", "*", "Unmotivated purple-to-pink gradient detected", "Use restrained semantic surface tokens instead of generic AI-slop gradients.", "Anti-Slop"))
        else:
            checks.append("zero_slop_gradients")
        if re.search(r"filter\s*:\s*blur\([4-9]\d+px\)", css_text, re.I):
            findings.append(_finding("ai-slop-blur-blob", "medium", "*", "Large decorative blur(>40px) glow blob detected", "Use crisp 1px hairline borders and specular top highlights.", "Anti-Slop"))
        else:
            checks.append("zero_uncontained_blur_blobs")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class ModernCSSAdoptionAuditor:
    auditor_id = "modern-css-adoption-auditor"
    agent_id = "modern-css-adoption-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        modern_hits = sum(1 for tok in ("@layer", "@container", ":has(", "oklch(", "color-mix(", "light-dark(", "text-wrap", "forced-colors", "prefers-contrast") if tok in css_text)
        if modern_hits >= 1 or "clamp(" in css_text:
            checks.append(f"modern_css_features_{modern_hits}")
        else:
            findings.append(_finding("low-modern-css-adoption", "low", "stylesheet", "No Baseline modern CSS features (@layer, @container, :has(), clamp, text-wrap) detected", "Adopt Baseline CSS features with @supports where required.", "Baseline CSS"))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class TokenCoverageAuditor:
    auditor_id = "token-coverage-auditor"
    agent_id = "token-coverage-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        var_refs = len(re.findall(r"var\(--[a-z0-9_-]+\)", css_text, re.I))
        non_token_css = re.sub(r"(?::root|\[data-theme[^\]]*\])\s*\{[^}]*\}", "", css_text)
        raw_hex = len(re.findall(r"#[0-9a-fA-F]{3,8}\b", non_token_css))
        if var_refs >= raw_hex:
            checks.append(f"token_refs_{var_refs}_vs_raw_{raw_hex}")
        else:
            findings.append(_finding("low-token-coverage", "medium", "stylesheet", f"Raw hex literals ({raw_hex}) outnumber semantic var(--*) references ({var_refs})", "Replace raw hexes outside :root/[data-theme] with semantic CSS variables.", "Token Coverage"))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class ResponsiveConflictAuditor:
    auditor_id = "responsive-conflict-auditor"
    agent_id = "responsive-conflict-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if re.search(r"(?:\.(?:topbar|site-header)|header)\s*\{[^}]*\b(?:min-)?height\s*:\s*(?:56|60|64|68|72)px", css_text) and "min-height: var(--nav-h)" not in css_text:
            findings.append(_finding("header-nav-h-mismatch", "moderate", ".topbar, .site-header", "Header uses fixed px height instead of var(--nav-h)", "Use min-height: var(--nav-h) on header and calc(100dvh - var(--nav-h)) on hero.", "WCAG 1.4.10", conflict_type="header_nav_height"))
        else:
            checks.append("header_aligned_with_nav_h")
        if "overflow-x: hidden" in css_text and "position: sticky" in css_text:
            findings.append(_finding("overflow-x-hidden-sticky", "serious", "html, body", "overflow-x: hidden breaks position: sticky descendants", "Replace overflow-x: hidden with overflow-x: clip.", "", conflict_type="overflow_sticky"))
        else:
            checks.append("no_overflow_sticky_conflict")
        if ":hover" in css_text and "@media (hover: hover)" not in css_text:
            findings.append(_finding("unguarded-hover-media", "minor", "*:hover", ":hover rules are not guarded by @media (hover: hover)", "Wrap pointer hover motion/elevation rules in @media (hover: hover).", "", conflict_type="touch_hover_leak"))
        else:
            checks.append("hover_media_guarded")
        m_toggle = re.search(r"(?<!\.topbar\s)\.mobile-toggle\s*\{[^}]*display\s*:\s*none", css_text)
        m_btn = re.search(r"\.btn\s*\{[^}]*display\s*:\s*(?:inline-)?flex", css_text)
        if m_toggle and m_btn and m_btn.start() > m_toggle.start():
            findings.append(_finding("mobile-toggle-desktop-leak", "serious", ".mobile-toggle", ".btn { display: inline-flex } overrides earlier .mobile-toggle { display: none } on desktop", "Use .topbar .mobile-toggle { display: none; } (higher specificity) and @media (min-width: 1025px) { .mobile-drawer { display: none; } }.", "", conflict_type="desktop_mobile_menu_leak"))
        else:
            checks.append("mobile_toggle_hidden_on_desktop")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class ForcedColorsAuditor:
    auditor_id = "forced-colors-auditor"
    agent_id = "forced-colors-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if "forced-colors" in css_text:
            checks.append("forced_colors_supported")
        else:
            findings.append(_finding("missing-forced-colors", "moderate", "@media (forced-colors: active)", "Missing @media (forced-colors: active) adaptation", "Add @media (forced-colors: active) border/outline rules.", "WCAG 1.4.11"))
        if "color-scheme" in css_text:
            checks.append("color_scheme_declared")
        else:
            findings.append(_finding("missing-color-scheme", "moderate", ":root, [data-theme]", "Missing CSS color-scheme declaration for native controls", "Declare color-scheme: dark / light on theme blocks.", ""))
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class SecurityUIAuditor:
    auditor_id = "security-ui-auditor"
    agent_id = "security-ui-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        unsafe_links = [
            m.group(0) for m in re.finditer(r"<a\b[^>]*target\s*=\s*[\"']_blank[\"'][^>]*>", html_text, re.I)
            if "noopener" not in m.group(0).lower()
        ]
        if unsafe_links:
            findings.append(_finding("unsafe-target-blank", "serious", "a[target='_blank']", f"{len(unsafe_links)} external link(s) missing rel='noopener noreferrer'", "Add rel='noopener noreferrer' to all target='_blank' links."))
        else:
            checks.append("safe_external_links")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


class AIProductUIAuditor:
    auditor_id = "ai-product-ui-auditor"
    agent_id = "ai-product-ui-auditor-agent"

    @classmethod
    def audit(cls, css_text: str, html_text: str = "") -> AuditorReport:
        t0 = time.perf_counter()
        checks, findings = [], []
        if re.search(r"\.innerHTML\s*=\s*(?:response|stream|model|ai|output)", html_text, re.I):
            findings.append(_finding("ai-ui-unsanitized-html", "moderate", "script", "Unsanitized innerHTML assignment from AI/model output detected", "Sanitize AI output or use textContent."))
        else:
            checks.append("safe_ai_ui_rendering")
        return _build_report(cls.auditor_id, cls.agent_id, t0, checks, findings)


StateCoverageAuditor = UIStatesAuditor
I18nRtlAuditor = I18nRTLAuditor
PerfAuditor = PerformanceCWVAuditor


ALL_SPECIALIZED_AUDITORS = [
    ColorAuditor,
    TypographyAuditor,
    SpacingAuditor,
    IconAuditor,
    ButtonAuditor,
    NavigationAuditor,
    FloorplanAuditor,
    MotionAnd3DAuditor,
    WCAG22Auditor,
    ContrastAPCAAuditor,
    FocusKeyboardAuditor,
    SemanticsAriaAuditor,
    MotionSafetyAuditor,
    PerformanceCWVAuditor,
    ResponsiveZoomAuditor,
    UIStatesAuditor,
    FormsAuditor,
    I18nRTLAuditor,
    ContentUXWritingAuditor,
    NielsenHeuristicsAuditor,
    CognitiveLoadAuditor,
    TrustConversionAuditor,
    AntiTemplateAuditor,
    ModernCSSAdoptionAuditor,
    TokenCoverageAuditor,
    ResponsiveConflictAuditor,
    ForcedColorsAuditor,
    SecurityUIAuditor,
    AIProductUIAuditor,
]


def select_uiux_skills_for_prompt(
    prompt: str,
    user_preferences: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Select UI/UX skills dynamically from user prompt & preferences (respecting negative triggers)."""
    p = prompt.lower()
    prefs = user_preferences or {}
    if any(tok in p for tok in ("cli-only", "backend-only", "headless", "no-ui")):
        return {
            "ui_required": False,
            "selected_skills": [],
            "theme": prefs.get("theme", "none"),
            "morphism": prefs.get("morphism", "none"),
        }

    selected = ["ux-pro", "ui-ux-engineering", "taste-skill", "design-system-engineering", "accessibility-engineering", "responsive-engineering"]
    if any(tok in p for tok in ("dashboard", "saas", "app", "table", "form", "state")):
        selected.append("frontend-engineering")
    if any(tok in p for tok in ("landing", "editorial", "blog", "typography", "docs", "public")):
        selected.append("typography-standards")
    if any(tok in p for tok in ("motion", "animation", "interactive", "hover", "transition")):
        selected.append("motion-design")

    return {
        "ui_required": True,
        "selected_skills": selected,
        "theme": prefs.get("theme", "user-choice (obsidian | editorial-light | swiss-minimal)"),
        "morphism": prefs.get("morphism", "user-choice (obsidian | neumorphism | brutalism | swiss | glass)"),
    }


def run_audited_uiux_build_pipeline(
    prompt: str,
    css_text: str,
    html_text: str,
    workspace_root: Optional[Path] = None,
    user_preferences: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Context-Engineered UI/UX Audit Pipeline with all 7 Auditors + Feedback Loop."""
    root = Path(workspace_root or Path.cwd()).resolve()
    skill_plan = select_uiux_skills_for_prompt(prompt, user_preferences=user_preferences)

    # Context Engineering: budget & pin active UI/UX context slices
    ctx = ContextManager(max_context_tokens=16_000)
    ctx.add_slice("user-prompt", "requirements", prompt, pinned=True)
    ctx.add_slice("selected-skills", "skills", ", ".join(skill_plan["selected_skills"]), pinned=True)
    ctx.add_slice("user-theme-prefs", "preferences", str(skill_plan), pinned=True)

    snap = ctx.snapshot()
    evolution = EvolutionEngine(root)
    reports: List[Dict[str, Any]] = []
    for idx, auditor_cls in enumerate(ALL_SPECIALIZED_AUDITORS):
        rep = auditor_cls.audit(css_text=css_text, html_text=html_text)
        reports.append(rep.to_dict())
        evolution.feedback.record_execution(
            agent_id=rep.agent_id,
            task_id=f"uiux-audit-{idx + 1}",
            success=rep.passed,
            latency_ms=rep.latency_ms,
            token_count=int(snap.get("used_tokens", snap.get("total_tokens", 0))),
            error_type=None if rep.passed else "UIUXAuditIssue",
            error_message="; ".join(rep.issues) if rep.issues else None,
        )

    weaknesses = evolution.feedback.analyze_weaknesses(failure_threshold=2)
    return {
        "passed": all(r["passed"] for r in reports),
        "skill_plan": skill_plan,
        "context_snapshot": snap,
        "auditors_count": len(reports),
        "auditors": reports,
        "feedback_metrics": evolution.feedback.get_metrics(),
        "feedback_proposals": weaknesses,
    }
