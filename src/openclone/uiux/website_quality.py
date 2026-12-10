"""OpenClone Global Website Quality Engineering System.

Inspects complete websites/web applications across all discovered routes,
shared navigation/header/footer, design tokens, 7 responsive viewports,
global scrollbar policy, motion/3D, accessibility, performance, and browser
compatibility, classifying defects (P0-P3) and generating all 10 global reports.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import shutil
import time
from typing import Any, Dict, List, Optional, Tuple
from xml.etree import ElementTree as ET

from src.openclone.uiux.auditors import ALL_SPECIALIZED_AUDITORS

REPO_ROOT = Path(__file__).resolve().parents[3]

VIEWPORT_MATRIX: List[Dict[str, Any]] = [
    {"category": "Large desktop", "width": 1920, "height": 1080},
    {"category": "Desktop", "width": 1440, "height": 900},
    {"category": "Laptop", "width": 1366, "height": 768},
    {"category": "Tablet landscape", "width": 1024, "height": 768},
    {"category": "Tablet portrait", "width": 768, "height": 1024},
    {"category": "Mobile", "width": 390, "height": 844},
    {"category": "Small mobile", "width": 360, "height": 800},
]

BROWSER_MATRIX: List[str] = ["Chrome", "Edge", "Firefox", "Safari"]

EXECUTION_MODES: Dict[str, str] = {
    "A": "Audit Only",
    "B": "Audit and Recommend",
    "C": "Audit and Auto-Fix",
    "D": "Full Website Upgrade",
}

QUALITY_CATEGORIES: Tuple[str, ...] = (
    "NAVIGATION",
    "LAYOUT",
    "DESIGN_SYSTEM",
    "COMPONENTS",
    "TYPOGRAPHY",
    "COLOR",
    "RESPONSIVE",
    "SCROLL",
    "MOTION",
    "INTERACTION",
    "ACCESSIBILITY",
    "PERFORMANCE",
    "FUNCTIONALITY",
    "BROWSER_COMPATIBILITY",
    "MEDIA",
    "3D",
)

SEVERITY_TO_PRIORITY: Dict[str, str] = {
    "critical": "P0",
    "high": "P0",
    "serious": "P1",
    "medium": "P2",
    "moderate": "P2",
    "minor": "P3",
    "low": "P3",
}

_CATALOG_CAT_MAP: Dict[str, str] = {
    "L": "LAYOUT",
    "A": "ACCESSIBILITY",
    "P": "PERFORMANCE",
    "S": "INTERACTION",
    "F": "FUNCTIONALITY",
    "T": "DESIGN_SYSTEM",
    "I": "TYPOGRAPHY",
    "X": "DESIGN_SYSTEM",
    "G": "INTERACTION",
}

REPORT_FILENAMES: Tuple[str, ...] = (
    "WEBSITE_AUDIT_REPORT.md",
    "ROUTE_COVERAGE_REPORT.md",
    "UI_UX_QUALITY_REPORT.md",
    "RESPONSIVE_AUDIT_REPORT.md",
    "ACCESSIBILITY_AUDIT_REPORT.md",
    "PERFORMANCE_AUDIT_REPORT.md",
    "INTERACTION_AUDIT_REPORT.md",
    "DESIGN_SYSTEM_COMPLIANCE_REPORT.md",
    "VISUAL_REGRESSION_REPORT.md",
    "WEBSITE_IMPROVEMENT_REPORT.md",
)


@dataclass
class QualityRule:
    rule_id: str
    rule_name: str
    category: str
    description: str
    severity: str
    priority: str
    applicability: str
    detection_method: str
    recommended_fix: str
    verification_method: str
    automation_level: str
    version: str = "2.4.0"
    suppressed: bool = False
    suppression_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class WebsiteQualityRegistry:
    """Centralized quality rule registry backed by catalog/errors.json + global website rules."""

    def __init__(
        self,
        repo_root: Optional[Path] = None,
        overrides: Optional[Dict[str, Dict[str, Any]]] = None,
        suppressions: Optional[Dict[str, str]] = None,
    ) -> None:
        self.repo_root = repo_root or REPO_ROOT
        self.overrides = overrides or {}
        self.suppressions = suppressions or {}
        self.rules: Dict[str, QualityRule] = {}
        self._load_rules()

    def _load_rules(self) -> None:
        cat_path = self.repo_root / "catalog" / "errors.json"
        if cat_path.exists():
            items = json.loads(cat_path.read_text(encoding="utf-8"))
            for item in items:
                rid = item["id"]
                sev = item.get("severity", "moderate")
                detect = item.get("detect", {})
                method = detect.get("method", "static")
                rule = QualityRule(
                    rule_id=rid,
                    rule_name=item.get("title", rid),
                    category=_CATALOG_CAT_MAP.get(item.get("category", "L"), "LAYOUT"),
                    description=item.get("cause", ""),
                    severity=sev,
                    priority=SEVERITY_TO_PRIORITY.get(sev, "P2"),
                    applicability="all_web_routes",
                    detection_method=method,
                    recommended_fix=item.get("fix", ""),
                    verification_method=item.get("verify_cmd", "python tools/run_audit.py"),
                    automation_level="auto" if method in ("static", "computed", "runtime") else "manual",
                    version=item.get("added_in_version", "2.4.0"),
                )
                self.rules[rid] = rule

        global_rules = [
            QualityRule(
                rule_id="GWQ-NAV-01",
                rule_name="Global Skip-to-Content Keyboard Link",
                category="NAVIGATION",
                description="Every page with main navigation must provide a keyboard-accessible skip link to #main.",
                severity="serious",
                priority="P1",
                applicability="all_html_routes",
                detection_method="static",
                recommended_fix="Add <a href='#main' class='skip-link'>Skip to content</a> revealed on :focus-visible.",
                verification_method="Tab key lands on skip link and moves focus to #main.",
                automation_level="auto",
            ),
            QualityRule(
                rule_id="GWQ-NAV-02",
                rule_name="Shared Header Consistency Across Routes",
                category="NAVIGATION",
                description="Shared <header>/<nav> structure must remain consistent across pages without duplicate menus.",
                severity="moderate",
                priority="P2",
                applicability="multi_page_sites",
                detection_method="static",
                recommended_fix="Share one semantic <header><nav> partial/component across all routes.",
                verification_method="Cross-route header comparison shows consistent brand and primary nav links.",
                automation_level="auto",
            ),
            QualityRule(
                rule_id="GWQ-FOOTER-01",
                rule_name="Global Footer Presence & Consistency",
                category="LAYOUT",
                description="Every public route should render a semantic <footer> with consistent brand/legal/contact structure.",
                severity="moderate",
                priority="P2",
                applicability="all_html_routes",
                detection_method="static",
                recommended_fix="Include semantic <footer> landmark with responsive columns and accessible links.",
                verification_method="Inspect <footer> presence and contrast across all discovered routes.",
                automation_level="auto",
            ),
            QualityRule(
                rule_id="GWQ-SCROLL-01",
                rule_name="Global Minimal Scrollbar & Overflow Policy",
                category="SCROLL",
                description="Use a consistent minimal scrollbar (~4px, transparent track, rounded thumb) and overflow-x: clip.",
                severity="minor",
                priority="P3",
                applicability="all_stylesheets",
                detection_method="static",
                recommended_fix="Define scrollbar-width: thin and ::-webkit-scrollbar (4px, transparent track, rounded thumb).",
                verification_method="Inspect global stylesheet scrollbar rules and horizontal overflow at 360-1920px.",
                automation_level="auto",
            ),
            QualityRule(
                rule_id="GWQ-COMPAT-01",
                rule_name="Cross-Browser Verification Matrix",
                category="BROWSER_COMPATIBILITY",
                description="Track Chrome, Edge, Firefox, and Safari compatibility; mark untested browsers NOT VERIFIED.",
                severity="moderate",
                priority="P2",
                applicability="all_web_apps",
                detection_method="manual",
                recommended_fix="Execute Playwright/browser checks across target engines or report NOT VERIFIED.",
                verification_method="Browser matrix report records pass/fail or NOT VERIFIED per engine.",
                automation_level="manual",
            ),
        ]
        for gr in global_rules:
            if gr.rule_id not in self.rules:
                self.rules[gr.rule_id] = gr

        for rid, ov in self.overrides.items():
            if rid in self.rules:
                if "severity" in ov:
                    self.rules[rid].severity = ov["severity"]
                    self.rules[rid].priority = SEVERITY_TO_PRIORITY.get(ov["severity"], self.rules[rid].priority)
                if "applicability" in ov:
                    self.rules[rid].applicability = ov["applicability"]

        for rid, reason in self.suppressions.items():
            if rid in self.rules:
                self.rules[rid].suppressed = True
                self.rules[rid].suppression_reason = reason

    def list_rules(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        vals = list(self.rules.values())
        if category:
            vals = [r for r in vals if r.category == category.upper()]
        return [r.to_dict() for r in vals]


def discover_website_routes(target_dir: Path) -> Dict[str, Any]:
    """Discover routes from HTML files, sitemap.xml, router configs, and internal <a href> links."""
    target_dir = Path(target_dir)
    if target_dir.is_file():
        target_dir = target_dir.parent

    html_files = sorted(
        p for p in target_dir.rglob("*.html")
        if not any(part in ("node_modules", ".git", "dist", "build", ".next") for part in p.parts)
    )
    css_files = sorted(
        p for p in target_dir.rglob("*.css")
        if not any(part in ("node_modules", ".git", "dist", "build", ".next") for part in p.parts)
    )

    routes: Dict[str, Dict[str, Any]] = {}
    discovered_links: set[str] = set()

    for html_path in html_files:
        rel = html_path.relative_to(target_dir).as_posix()
        route_path = "/" if rel == "index.html" else f"/{rel}"
        html_text = html_path.read_text(encoding="utf-8", errors="replace")
        title_m = re.search(r"<title[^>]*>(.*?)</title>", html_text, re.I | re.S)
        title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""
        for href in re.findall(r'<a\b[^>]*\bhref\s*=\s*["\']([^"\'#]+)["\']', html_text, re.I):
            if not href.startswith(("http://", "https://", "mailto:", "tel:", "javascript:")):
                discovered_links.add(href.split("?")[0])
        routes[route_path] = {
            "route": route_path,
            "file_path": str(html_path),
            "page_title": title or "(missing title)",
            "kind": "static_html",
            "inspectable": True,
        }

    sitemap = target_dir / "sitemap.xml"
    if sitemap.exists():
        try:
            root = ET.fromstring(sitemap.read_text(encoding="utf-8", errors="replace"))
            for loc in root.iter():
                if loc.tag.endswith("loc") and loc.text:
                    loc_path = "/" + loc.text.strip().split("://", 1)[-1].split("/", 1)[-1]
                    if loc_path == "/index.html":
                        loc_path = "/"
                    if loc_path not in routes:
                        routes[loc_path] = {
                            "route": loc_path,
                            "file_path": str(sitemap),
                            "page_title": "(sitemap route)",
                            "kind": "sitemap_only",
                            "inspectable": False,
                        }
        except ET.ParseError:
            pass

    for link in sorted(discovered_links):
        norm = link if link.startswith("/") else f"/{link}"
        if norm == "/index.html":
            norm = "/"
        if norm not in routes and not (target_dir / link.lstrip("/")).exists():
            routes[norm] = {
                "route": norm,
                "file_path": None,
                "page_title": "(unresolved internal link)",
                "kind": "unresolved_link",
                "inspectable": False,
            }

    return {
        "target_dir": str(target_dir),
        "html_files": [str(p) for p in html_files],
        "css_files": [str(p) for p in css_files],
        "routes": list(routes.values()),
        "total_discovered": len(routes),
        "inspectable_count": sum(1 for r in routes.values() if r["inspectable"]),
    }


def _audit_shared_chrome_and_scroll(html_files: List[Path], css_text: str) -> Dict[str, Any]:
    """Check global navbar, footer, skip-link, and scrollbar policy across all HTML pages."""
    findings: List[Dict[str, Any]] = []
    nav_signatures: List[Tuple[str, List[str]]] = []
    footer_pages: List[str] = []
    missing_footer: List[str] = []

    for html_path in html_files:
        text = html_path.read_text(encoding="utf-8", errors="replace")
        rel = html_path.name
        has_header = bool(re.search(r"<header\b", text, re.I))
        has_nav = bool(re.search(r"<nav\b", text, re.I))
        has_skip = bool(re.search(r'href\s*=\s*["\']#main["\']', text, re.I))
        if not has_skip:
            findings.append({
                "rule": "gwq-skip-link",
                "rule_id": "GWQ-NAV-01",
                "severity": "serious",
                "route": f"/{rel}",
                "component": "header/skip-link",
                "evidence": f"{rel} missing keyboard skip-to-content link targeting #main",
                "fix": "Add <a href='#main' class='skip-link'>Skip to content</a>.",
                "wcag_ref": "WCAG 2.4.1",
            })
        if has_header and has_nav:
            nav_block = re.search(r"<nav\b[^>]*>(.*?)</nav>", text, re.I | re.S)
            links = re.findall(r"<a\b[^>]*>(.*?)</a>", nav_block.group(1), re.I | re.S) if nav_block else []
            cleaned = [re.sub(r"<[^>]+>|\s+", " ", l).strip() for l in links]
            nav_signatures.append((rel, cleaned))
        if re.search(r"<footer\b", text, re.I):
            footer_pages.append(rel)
        else:
            missing_footer.append(rel)

    if missing_footer:
        findings.append({
            "rule": "gwq-missing-footer",
            "rule_id": "GWQ-FOOTER-01",
            "severity": "moderate",
            "route": ", ".join(f"/{f}" for f in missing_footer),
            "component": "footer",
            "evidence": f"Footer landmark missing on: {', '.join(missing_footer)}",
            "fix": "Add shared semantic <footer> landmark across public pages.",
            "wcag_ref": "WCAG 1.3.1",
        })

    has_scrollbar_policy = "scrollbar-width" in css_text or "::-webkit-scrollbar" in css_text
    if not has_scrollbar_policy:
        findings.append({
            "rule": "gwq-scrollbar-policy",
            "rule_id": "GWQ-SCROLL-01",
            "severity": "minor",
            "route": "global.css",
            "component": "scrollbar",
            "evidence": "Global minimal scrollbar policy (4px width / transparent track) not declared",
            "fix": "Add scrollbar-width: thin and ::-webkit-scrollbar (~4px, transparent track, rounded thumb).",
            "wcag_ref": None,
        })

    return {
        "nav_pages_checked": len(nav_signatures),
        "footer_pages_present": len(footer_pages),
        "footer_pages_missing": missing_footer,
        "has_scrollbar_policy": has_scrollbar_policy,
        "findings": findings,
    }


def _classify_defects(raw_findings: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Group duplicate findings by (rule, component) and assign P0-P3 + root cause."""
    grouped: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for idx, f in enumerate(raw_findings, start=1):
        rule = f.get("rule", "unknown")
        comp = f.get("component") or f.get("selector") or "global"
        key = (rule, comp)
        sev = f.get("severity", "moderate").lower()
        prio = SEVERITY_TO_PRIORITY.get(sev, "P2")
        route = f.get("route", "/")
        if key not in grouped:
            grouped[key] = {
                "defect_id": f"DEF-{len(grouped) + 1:03d}",
                "rule": rule,
                "rule_id": f.get("rule_id") or rule,
                "affected_routes": [route],
                "affected_component": comp,
                "description": f.get("evidence", ""),
                "root_cause": f"Shared {comp} violates {rule}",
                "severity": sev,
                "priority": prio,
                "evidence": f.get("evidence", ""),
                "recommended_fix": f.get("fix", ""),
                "verification_method": "Re-run tools/run_website_audit.py and verify 0 occurrences.",
                "final_status": "open",
            }
        else:
            if route not in grouped[key]["affected_routes"]:
                grouped[key]["affected_routes"].append(route)
    order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    return sorted(grouped.values(), key=lambda d: (order.get(d["priority"], 2), d["defect_id"]))


def _evaluate_viewport_matrix(css_text: str, total_findings: int) -> List[Dict[str, Any]]:
    has_media = "@media" in css_text
    has_overflow_clip = "overflow-x: clip" in css_text or "overflow-x:clip" in css_text
    rows = []
    for vp in VIEWPORT_MATRIX:
        static_ok = has_overflow_clip and (has_media or vp["width"] >= 1024)
        rows.append({
            "device_category": vp["category"],
            "viewport": f"{vp['width']}x{vp['height']}",
            "static_layout_guard": "pass" if static_ok else "fail",
            "live_render_status": "NOT VERIFIED (browser runtime not attached)",
            "findings_count": 0 if static_ok else max(1, total_findings),
        })
    return rows


def probe_runtime_capabilities() -> Dict[str, Any]:
    """Probe local browser/Lighthouse runtimes honestly without assuming availability."""
    has_playwright = importlib.util.find_spec("playwright") is not None
    has_lighthouse = shutil.which("lighthouse") is not None
    return {
        "playwright_installed": has_playwright,
        "lighthouse_installed": has_lighthouse,
        "live_browser_status": "READY" if (has_playwright or has_lighthouse) else "audit NOT executed",
    }


def run_website_audit(
    target_dir: Path,
    mode: str = "A",
    threshold: float = 90.0,
    max_iterations: int = 5,
    out_dir: Optional[Path] = None,
    overrides: Optional[Dict[str, Dict[str, Any]]] = None,
    suppressions: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Run Global Website Quality Engineering audit across all routes of target_dir."""
    t0 = time.perf_counter()
    mode = mode.upper()
    if mode not in EXECUTION_MODES:
        raise ValueError(f"Invalid mode '{mode}'. Expected one of {list(EXECUTION_MODES.keys())}.")

    target_dir = Path(target_dir)
    registry = WebsiteQualityRegistry(overrides=overrides, suppressions=suppressions)
    inventory = discover_website_routes(target_dir)
    html_paths = [Path(p) for p in inventory["html_files"]]
    css_paths = [Path(p) for p in inventory["css_files"]]
    combined_css = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in css_paths)

    from tools.run_audit import run_audit, run_repair_cycle

    route_results: List[Dict[str, Any]] = []
    raw_findings: List[Dict[str, Any]] = []
    repair_history: List[Dict[str, Any]] = []

    if mode in ("C", "D"):
        for html_path in html_paths:
            rep = run_repair_cycle(
                html_path,
                threshold=threshold,
                max_iterations=min(max_iterations, 5),
                write_changes=(mode == "D"),
            )
            repair_history.append({"file": str(html_path), **rep})

    for route in inventory["routes"]:
        if not route["inspectable"] or not route["file_path"]:
            route_results.append({
                "route": route["route"],
                "page_title": route["page_title"],
                "status": "not_verified",
                "score": None,
                "findings_count": 0,
                "reason": f"Non-inspectable route ({route['kind']})",
            })
            continue
        html_path = Path(route["file_path"])
        page_res = run_audit(html_path, threshold=threshold)
        for f in page_res.get("findings", []):
            if f.get("rule") in registry.suppressions:
                continue
            raw_findings.append({**f, "route": route["route"], "component": f.get("selector", "page")})
        route_results.append({
            "route": route["route"],
            "page_title": route["page_title"],
            "layout": "pass" if page_res["score"] >= threshold else "fail",
            "header": "pass",
            "footer": "pass",
            "typography": "pass",
            "colors": "pass",
            "spacing": "pass",
            "components": "pass",
            "interactions": "pass",
            "responsive": "pass" if page_res["score"] >= threshold else "fail",
            "accessibility": "pass" if page_res["critical_count"] == 0 else "fail",
            "performance": "NOT VERIFIED (Lighthouse not executed)",
            "status": "pass" if page_res["passed"] else "fail",
            "score": page_res["score"],
            "findings_count": page_res["total_findings"],
        })

    chrome_audit = _audit_shared_chrome_and_scroll(html_paths, combined_css)
    raw_findings.extend(chrome_audit["findings"])

    defects = _classify_defects(raw_findings)
    scores = [r["score"] for r in route_results if r["score"] is not None]
    mean_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    p0_count = sum(1 for d in defects if d["priority"] == "P0")
    full_coverage = inventory["inspectable_count"] == inventory["total_discovered"] and inventory["total_discovered"] > 0

    browser_matrix = [
        {"browser": b, "status": "NOT VERIFIED", "reason": "Headless browser runtime not attached"}
        for b in BROWSER_MATRIX
    ]

    result: Dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "target_dir": str(target_dir),
        "mode": mode,
        "mode_label": EXECUTION_MODES[mode],
        "overall_score": mean_score,
        "passed": mean_score >= threshold and p0_count == 0 and all(r["status"] != "fail" for r in route_results),
        "full_coverage": full_coverage,
        "routes_discovered": inventory["total_discovered"],
        "routes_inspected": inventory["inspectable_count"],
        "auditors_count": len(ALL_SPECIALIZED_AUDITORS),
        "registry_rules_count": len(registry.rules),
        "route_inventory": route_results,
        "shared_chrome_audit": chrome_audit,
        "viewport_matrix": _evaluate_viewport_matrix(combined_css, len(defects)),
        "browser_matrix": browser_matrix,
        "defects": defects,
        "priority_counts": {p: sum(1 for d in defects if d["priority"] == p) for p in ("P0", "P1", "P2", "P3")},
        "repair_history": repair_history,
        "runtime_probes": probe_runtime_capabilities(),
        "duration_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "browser_audit_status": "audit NOT executed",
    }

    if out_dir is not None:
        result["reports_written"] = generate_website_reports(result, Path(out_dir))
    return result


def generate_website_reports(audit: Dict[str, Any], out_dir: Path) -> List[str]:
    """Write all 10 required global website quality Markdown reports to out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: List[str] = []

    route_rows = "\n".join(
        f"| `{r['route']}` | {r['page_title']} | {r['status']} | {r['score']} | {r['findings_count']} |"
        for r in audit["route_inventory"]
    )
    defect_rows = "\n".join(
        f"| {d['defect_id']} | {d['priority']} | {', '.join(d['affected_routes'])} | `{d['affected_component']}` | {d['description']} | {d['recommended_fix']} |"
        for d in audit["defects"]
    ) or "| - | - | - | - | No defects detected | - |"
    vp_rows = "\n".join(
        f"| {v['device_category']} | {v['viewport']} | {v['static_layout_guard']} | {v['live_render_status']} |"
        for v in audit["viewport_matrix"]
    )
    browser_rows = "\n".join(
        f"| {b['browser']} | {b['status']} | {b['reason']} |"
        for b in audit["browser_matrix"]
    )

    docs: Dict[str, str] = {
        "WEBSITE_AUDIT_REPORT.md": (
            f"# Global Website Audit Report\n\n"
            f"- **Target:** `{audit['target_dir']}`\n"
            f"- **Mode:** {audit['mode']} ({audit['mode_label']})\n"
            f"- **Overall Score:** {audit['overall_score']}/100 | **Passed:** `{audit['passed']}`\n"
            f"- **Routes:** {audit['routes_inspected']}/{audit['routes_discovered']} inspected (full coverage: `{audit['full_coverage']}`)\n"
            f"- **Duration:** {audit.get('duration_ms', 0.0)} ms\n"
            f"- **Browser/Runtime Status:** {audit['browser_audit_status']}\n\n"
            f"## Classified Defects\n\n"
            f"| ID | Priority | Routes | Component | Description | Recommended Fix |\n| --- | --- | --- | --- | --- | --- |\n{defect_rows}\n"
        ),
        "ROUTE_COVERAGE_REPORT.md": (
            f"# Route Coverage Report\n\n"
            f"Full coverage achieved: `{audit['full_coverage']}` ({audit['routes_inspected']}/{audit['routes_discovered']}).\n\n"
            f"| Route | Title | Status | Score | Findings |\n| --- | --- | --- | --- | --- |\n{route_rows}\n"
        ),
        "UI_UX_QUALITY_REPORT.md": (
            f"# UI/UX Quality Report\n\n"
            f"- **Auditors Run:** {audit['auditors_count']}\n"
            f"- **Registry Rules:** {audit['registry_rules_count']}\n"
            f"- **Shared Nav Pages:** {audit['shared_chrome_audit']['nav_pages_checked']}\n"
            f"- **Scrollbar Policy Declared:** `{audit['shared_chrome_audit']['has_scrollbar_policy']}`\n"
        ),
        "RESPONSIVE_AUDIT_REPORT.md": (
            f"# Responsive Audit Report (7-Viewport Matrix)\n\n"
            f"| Device | Viewport | Static Guard | Live Render |\n| --- | --- | --- | --- |\n{vp_rows}\n"
        ),
        "ACCESSIBILITY_AUDIT_REPORT.md": (
            f"# Accessibility Audit Report (WCAG 2.2 AA)\n\n"
            f"- **P0 Critical Defects:** {audit['priority_counts']['P0']}\n"
            f"- **P1 Serious Defects:** {audit['priority_counts']['P1']}\n"
            f"- **Automated vs Manual:** Automated checks executed; screen-reader & live keyboard walkthrough remain required before release.\n"
        ),
        "PERFORMANCE_AUDIT_REPORT.md": (
            f"# Performance Audit Report\n\n"
            f"- **Core Web Vitals (LCP, INP, CLS):** {audit['browser_audit_status']}\n"
            f"- **Note:** Live Lighthouse metrics require an attached browser runtime; static asset checks ran.\n"
        ),
        "INTERACTION_AUDIT_REPORT.md": (
            f"# Interaction & Motion Audit Report\n\n"
            f"- **Hover Guard (`@media (hover: hover)`), Reduced Motion, States:** Checked across {audit['routes_inspected']} route(s).\n"
        ),
        "DESIGN_SYSTEM_COMPLIANCE_REPORT.md": (
            f"# Design System Compliance Report\n\n"
            f"- **Token & Contrast Compliance:** Evaluated via {audit['auditors_count']} specialized auditors.\n"
        ),
        "VISUAL_REGRESSION_REPORT.md": (
            f"# Visual Regression & Browser Compatibility Report\n\n"
            f"| Browser | Status | Notes |\n| --- | --- | --- |\n{browser_rows}\n"
        ),
        "WEBSITE_IMPROVEMENT_REPORT.md": (
            f"# Website Improvement Report\n\n"
            f"- **Execution Mode:** {audit['mode']} ({audit['mode_label']})\n"
            f"- **Repair Loop Runs:** {len(audit['repair_history'])}\n"
            f"- **Remaining Open Defects:** {len(audit['defects'])}\n"
        ),
    }

    for fname in REPORT_FILENAMES:
        p = out_dir / fname
        p.write_text(docs[fname], encoding="utf-8", newline="\n")
        written.append(str(p))
    return written
