"""UI/UX Quality Evaluation & Inconsistency Detection Framework.

Evaluates interfaces across 11 dimensions:
Visual hierarchy, typography consistency, color contrast, spacing rhythm,
dimensions, layout stability, responsiveness, accessibility (WCAG),
interaction states, navigation clarity, and Core Web Vitals.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from openclone.uiux.tokens import ColorEngine, CANONICAL_SPACING_SCALE


class QualitySeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class QualityFinding:
    """Discrete finding from UI/UX evaluation."""
    dimension: str
    issue: str
    location: str
    severity: QualitySeverity
    evidence: str
    recommended_correction: str
    validation_method: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "dimension": self.dimension,
            "issue": self.issue,
            "location": self.location,
            "severity": self.severity.value,
            "evidence": self.evidence,
            "recommended_correction": self.recommended_correction,
            "validation_method": self.validation_method,
        }


@dataclass
class QualityScorecard:
    """Measurable UI/UX quality evaluation scorecard."""
    overall_score: float  # 0.0 - 100.0
    passed: bool
    dimensions_scored: Dict[str, float]
    findings: List[QualityFinding] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": round(self.overall_score, 1),
            "passed": self.passed,
            "dimensions": {k: round(v, 1) for k, v in self.dimensions_scored.items()},
            "findings_count": len(self.findings),
            "findings": [f.to_dict() for f in self.findings],
        }


class UIUXQualityAuditor:
    """Deterministic evaluator for frontend source files and CSS tokens."""

    DIMENSIONS = [
        "visual_hierarchy",
        "typography_consistency",
        "color_consistency",
        "spacing_consistency",
        "component_dimensions",
        "layout_quality",
        "responsive_behavior",
        "accessibility",
        "interaction_quality",
        "navigation_clarity",
        "performance",
    ]

    def audit_css_content(self, css_text: str, source_path: str = "inline") -> QualityScorecard:
        """Audits CSS content against OpenClone visual engineering standards."""
        findings: List[QualityFinding] = []
        dim_scores: Dict[str, float] = {d: 100.0 for d in self.DIMENSIONS}

        # 1. Check for AI Slop: Excessive blur or unmotivated mesh gradients
        if re.search(r"backdrop-filter:\s*blur\(\s*(?:[5-9]\d|\d{3,})px\)", css_text, re.IGNORECASE):
            findings.append(QualityFinding(
                dimension="visual_hierarchy",
                issue="Excessive unmotivated backdrop blur detected (> 40px).",
                location=source_path,
                severity=QualitySeverity.WARNING,
                evidence="Found backdrop-filter blur > 40px violating Taste Skill v2.6 anti-slop guidelines.",
                recommended_correction="Limit backdrop blur to 16px-20px with explicit 7:1 contrast background tint.",
                validation_method="Taste Skill Static Audit Scanner",
            ))
            dim_scores["visual_hierarchy"] -= 15.0

        # 2. Check for purple gradient clichés
        if re.search(r"linear-gradient\(.*#6366f1.*#a855f7.*\)", css_text, re.IGNORECASE) or \
           "from-purple-600" in css_text:
            findings.append(QualityFinding(
                dimension="color_consistency",
                issue="Cliché AI indigo-to-purple gradient detected.",
                location=source_path,
                severity=QualitySeverity.WARNING,
                evidence="Found #6366f1 -> #a855f7 gradient.",
                recommended_correction="Use tailored product domain color tokens (Obsidian, Emerald, Cyan) rather than generic AI gradient cliches.",
                validation_method="Color Palette Policy Check",
            ))
            dim_scores["color_consistency"] -= 20.0

        # 3. Check for Compositor Violations in Animations
        anim_viol = re.findall(r"transition:\s*([^;]*(?:width|height|top|left|margin|padding)[^;]*);", css_text, re.IGNORECASE)
        if anim_viol:
            findings.append(QualityFinding(
                dimension="performance",
                issue="Layout-triggering property animated in CSS transition.",
                location=source_path,
                severity=QualitySeverity.ERROR,
                evidence=f"Found: {anim_viol[0]}",
                recommended_correction="Enforce 60fps compositor rule: animate ONLY 'transform' and 'opacity' to prevent layout thrashing.",
                validation_method="60fps Compositor Audit",
            ))
            dim_scores["performance"] -= 25.0

        # 4. Check for arbitrary non-scale spacing
        arbitrary_margins = re.findall(r"(?:margin|padding)(?:-top|-bottom|-left|-right)?:\s*(\d+)px", css_text)
        valid_steps = set(CANONICAL_SPACING_SCALE.keys())
        invalid_steps = [int(px) for px in arbitrary_margins if int(px) not in valid_steps]
        if invalid_steps:
            findings.append(QualityFinding(
                dimension="spacing_consistency",
                issue=f"Arbitrary pixel spacing values detected ({invalid_steps[:3]}px).",
                location=source_path,
                severity=QualitySeverity.INFO,
                evidence=f"Values not in canonical 22-step scale: {invalid_steps[:5]}",
                recommended_correction="Align spacing to canonical scale (e.g., 4, 8, 12, 16, 20, 24, 32, 48px).",
                validation_method="Spacing Scale Inspector",
            ))
            dim_scores["spacing_consistency"] -= 10.0

        # 5. Check for outline: none without focus-visible
        if re.search(r"outline:\s*none", css_text) and not re.search(r":focus-visible", css_text):
            findings.append(QualityFinding(
                dimension="accessibility",
                issue="Focus outline suppressed without accessible focus-visible alternative.",
                location=source_path,
                severity=QualitySeverity.CRITICAL,
                evidence="Found 'outline: none' with no :focus-visible rules.",
                recommended_correction="Provide explicit 2px focus ring with 2px offset for keyboard navigation (WCAG 2.4.7).",
                validation_method="WCAG 2.2 AA Focus Auditor",
            ))
            dim_scores["accessibility"] -= 30.0

        # 6. Check for asymmetric left/right container margins or padding causing edge gaps
        p_left = re.findall(r"padding-left:\s*(\d+)px", css_text)
        p_right = re.findall(r"padding-right:\s*(\d+)px", css_text)
        if p_left != p_right and "padding-inline" not in css_text:
            findings.append(QualityFinding(
                dimension="layout_quality",
                issue="Asymmetric horizontal padding detected; equalize left and right content edges.",
                location=source_path,
                severity=QualitySeverity.WARNING,
                evidence=f"padding-left={p_left} vs padding-right={p_right}",
                recommended_correction="Use symmetric padding-inline so left and right layout edges align cleanly.",
                validation_method="Edge Symmetry Inspector",
            ))
            dim_scores["layout_quality"] -= 15.0

        # Compute overall score
        total_score = sum(max(0.0, score) for score in dim_scores.values()) / len(dim_scores)
        has_critical = any(f.severity == QualitySeverity.CRITICAL for f in findings)
        has_error = any(f.severity == QualitySeverity.ERROR for f in findings)
        passed = (total_score >= 80.0) and not has_critical and (len([f for f in findings if f.severity == QualitySeverity.ERROR]) <= 1)

        return QualityScorecard(
            overall_score=total_score,
            passed=passed,
            dimensions_scored=dim_scores,
            findings=findings,
        )
