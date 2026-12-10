"""UI Analysis Engine evaluating visual quality, compatibility, accessibility, security, and licensing."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from openclone.uiux.anti_patterns import AntiPatternScanner, AntiPatternSeverity
from openclone.uiux.hallmark_adapter import HallmarkFrontendEngine
from openclone.uiux.impeccable_auditor import ImpeccableAuditor
from openclone.uiux.quality import UIUXQualityAuditor
from openclone.uiux.ecosystem.library_registry import UILibraryRegistry
from openclone.uiux.ecosystem.models import UIAnalysisReport, UIComponentEntry, UILicenseType


class UIAnalysisEngine:
    """Evaluates UI components across 7 engineering and governance dimensions by reusing OpenClone auditors."""

    UNSAFE_CODE_PATTERNS = [
        (r"\beval\s*\(", "CRITICAL", "Dynamic code execution via eval() detected"),
        (r"\bnew\s+Function\s*\(", "CRITICAL", "Dynamic Function constructor detected"),
        (r"dangerouslySetInnerHTML", "HIGH", "Raw HTML injection via dangerouslySetInnerHTML requires sanitization"),
        (r"\bdocument\.write\s*\(", "CRITICAL", "Unsafe document.write() sink detected"),
        (r"\.innerHTML\s*=", "HIGH", "Direct innerHTML assignment risks XSS"),
        (r"curl\s+.*\|\s*(?:ba)?sh", "CRITICAL", "Remote pipe-to-shell command detected (blind remote execution forbidden)"),
        (r"(?:api_key|secret_key|password|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}['\"]", "CRITICAL", "Hardcoded credential pattern detected"),
    ]

    def __init__(self, registry: UILibraryRegistry):
        self.registry = registry
        self.hallmark = HallmarkFrontendEngine()
        self.impeccable = ImpeccableAuditor()
        self.anti_pattern_scanner = AntiPatternScanner()
        self.quality_auditor = UIUXQualityAuditor()

    def analyze_component(
        self,
        entry: UIComponentEntry,
        target_framework: str = "react",
        target_styling: str = "tailwind",
        commercial_project: bool = True,
    ) -> UIAnalysisReport:
        """Analyze an indexed component entry across visual quality, stack fit, deps, license, and security."""
        combined_code = "\n".join([entry.preview_markup, entry.preview_styles]).strip()
        return self.analyze_code(
            target_id=entry.component_id,
            library_id=entry.library_id,
            code=combined_code,
            supported_frameworks=entry.frameworks,
            supported_styling=entry.styling,
            dependencies=entry.dependencies,
            estimated_bundle_kb=entry.estimated_bundle_kb,
            license_tier=entry.license_tier,
            target_framework=target_framework,
            target_styling=target_styling,
            commercial_project=commercial_project,
        )

    def analyze_code(
        self,
        target_id: str,
        library_id: str,
        code: str,
        supported_frameworks: Optional[List[str]] = None,
        supported_styling: Optional[List[str]] = None,
        dependencies: Optional[List[str]] = None,
        estimated_bundle_kb: float = 4.0,
        license_tier: str = "free",
        target_framework: str = "react",
        target_styling: str = "tailwind",
        commercial_project: bool = True,
    ) -> UIAnalysisReport:
        lib = self.registry.get(library_id)
        deps = dependencies or []
        frameworks = supported_frameworks or (lib.supported_frameworks if lib else ["react", "html"])
        stylings = supported_styling or (lib.styling_technologies if lib else ["tailwind", "css"])
        recommendations: List[str] = []

        # 1. Visual Quality (Reuse Hallmark + Impeccable + AntiPatternScanner)
        hallmark_res = self.hallmark.validate_markup(code)
        impeccable_rep = self.impeccable.audit_css_or_markup(code, target_id)
        anti_findings = self.anti_pattern_scanner.scan_content(code, target_id)
        css_scorecard = self.quality_auditor.audit_css_content(code, target_id)

        visual_score = (
            hallmark_res["craft_score"] * 40.0
            + (impeccable_rep.grid_compliance_pct * 0.35)
            + (css_scorecard.overall_score * 0.25)
        )
        critical_anti = [f for f in anti_findings if f.severity == AntiPatternSeverity.CRITICAL]
        if not hallmark_res["passed"]:
            recommendations.extend(hallmark_res["violations"])
        if impeccable_rep.detected_spacing_anomalies:
            recommendations.extend(impeccable_rep.detected_spacing_anomalies)
        for f in anti_findings[:5]:
            recommendations.append(f"[{f.pattern_id}] {f.pattern_name}: {f.recommended_alternative}")

        # 2. Framework & Styling Compatibility
        fw_match = any(target_framework.lower() in f.lower() for f in frameworks)
        # HTML/CSS components are portable into React JSX after attribute normalization
        portable_from_html = ("html" in [f.lower() for f in frameworks]) and target_framework.lower() in ("react", "nextjs", "vue")
        has_html_dom_attrs = bool(re.search(r"\bclass=", code)) or bool(re.search(r"\bfor=", code))
        style_match = any(target_styling.lower() in s.lower() for s in stylings) or "css" in [s.lower() for s in stylings]
        if not fw_match and not portable_from_html:
            recommendations.append(f"Framework mismatch: '{target_id}' targets {frameworks}, not '{target_framework}'.")
        fw_compat = {
            "compatible": fw_match or portable_from_html,
            "native_match": fw_match,
            "requires_jsx_adaptation": (target_framework.lower() in ("react", "nextjs") and has_html_dom_attrs) or (portable_from_html and not fw_match),
            "styling_compatible": style_match,
            "supported_frameworks": frameworks,
        }

        # 3. Responsive Behavior
        has_breakpoints = any(bp in code for bp in ("sm:", "md:", "lg:", "xl:", "@media", "overflow-x-auto", "grid-cols-1", "max-w-"))
        fixed_wide_px = bool(re.search(r"width:\s*(?:[6-9]\d{2}|\d{4,})px", code))
        responsive_score = 92.0 if has_breakpoints else 76.0
        if fixed_wide_px:
            responsive_score -= 25.0
            recommendations.append("Fixed pixel width >= 600px detected; use responsive max-width or fluid grid percentages.")

        # 4. Accessibility
        has_a11y_attrs = any(tok in code.lower() for tok in ("aria-", "role=", "<button", "<main", "<nav", "<label", "focus-visible"))
        has_outline_suppression = "outline: none" in code.lower() and "focus-visible" not in code.lower()
        accessibility_score = 90.0 if has_a11y_attrs and impeccable_rep.wcag_contrast_pass else 70.0
        if has_outline_suppression:
            accessibility_score -= 30.0
            recommendations.append("Outline suppressed without focus-visible replacement (WCAG 2.4.7 failure).")
        if not impeccable_rep.wcag_contrast_pass:
            accessibility_score -= 20.0
            recommendations.extend(impeccable_rep.typography_recommendations)

        # 5. Performance
        perf_score = css_scorecard.dimensions_scored.get("performance", 95.0)
        if estimated_bundle_kb > 25.0:
            perf_score -= 10.0
            recommendations.append(f"Estimated bundle footprint ({estimated_bundle_kb}KB) is moderate; consider code-splitting.")
        if "framer-motion" in deps and "prefers-reduced-motion" not in code.lower():
            recommendations.append("Include prefers-reduced-motion / MotionConfig reducedMotion='user' for kinetic animations.")

        # 6. Dependency Audit
        heavy_deps = [d for d in deps if d in ("framer-motion", "three", "gsap")]
        dependency_audit = {
            "packages": deps,
            "package_count": len(deps),
            "zero_js_dependencies": len(deps) == 0,
            "heavy_animation_deps": heavy_deps,
            "requires_install_approval": len(deps) > 0,
        }

        # 7. Licensing Validation
        license_warnings: List[str] = []
        commercial_ok = True
        if lib:
            commercial_ok = lib.commercial_allowed
            if commercial_project and not commercial_ok:
                license_warnings.append(f"Library '{lib.name}' restricts commercial usage.")
            if lib.attribution_required:
                license_warnings.append(f"Attribution required by {lib.name} free/open tier.")
            if license_tier == "paid_template" or (lib.license_type == UILicenseType.OPEN_SNIPPETS_PAID_TEMPLATES and "template" in target_id):
                license_warnings.append("Paid template license required before production/commercial deployment.")
            if lib.redistribution_restricted:
                license_warnings.append("Cannot redistribute raw component collection as competing UI pack.")
        license_audit = {
            "license_type": lib.license_type.value if lib else "Unknown (Inspect Before Use)",
            "commercial_allowed": commercial_ok,
            "license_tier": license_tier,
            "warnings": license_warnings,
            "cleared_for_app_use": commercial_ok and (license_tier != "paid_template"),
        }

        # 8. Static Security Scan (Never execute blind code)
        security_findings: List[Dict[str, str]] = []
        for pattern, severity, message in self.UNSAFE_CODE_PATTERNS:
            if re.search(pattern, code, re.IGNORECASE):
                security_findings.append({"severity": severity, "issue": message})
                recommendations.append(f"[SECURITY {severity}] {message}")

        has_critical_security = any(f["severity"] == "CRITICAL" for f in security_findings)
        security_scan = {
            "passed": not has_critical_security and len(security_findings) == 0,
            "critical_blocked": has_critical_security,
            "findings": security_findings,
            "blind_execution_blocked": True,
        }

        overall = (
            visual_score * 0.25
            + (100.0 if fw_compat["compatible"] else 40.0) * 0.15
            + responsive_score * 0.15
            + accessibility_score * 0.20
            + perf_score * 0.15
            + (100.0 if security_scan["passed"] else 0.0) * 0.10
        )

        approved = (
            not has_critical_security
            and len(critical_anti) == 0
            and fw_compat["compatible"]
            and license_audit["cleared_for_app_use"]
            and overall >= 70.0
        )

        return UIAnalysisReport(
            target_id=target_id,
            library_id=library_id,
            visual_quality_score=visual_score,
            anti_slop_passed=hallmark_res["passed"] and len(critical_anti) == 0,
            grid_compliance_pct=impeccable_rep.grid_compliance_pct,
            framework_compatibility=fw_compat,
            responsive_score=responsive_score,
            accessibility_score=accessibility_score,
            performance_score=perf_score,
            dependency_audit=dependency_audit,
            license_audit=license_audit,
            security_scan=security_scan,
            overall_score=overall,
            approved_for_integration=approved,
            recommendations=recommendations,
        )
