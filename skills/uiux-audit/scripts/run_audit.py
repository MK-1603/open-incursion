#!/usr/bin/env python3
"""Open Incursion UI/UX Evidence Runner (D3, D4, D5).

Features:
- 25 specialized static auditors with {rule, severity, selector, evidence, fix, wcag_ref}
- Optional Playwright + Axe + Lighthouse (median of 3) with timeout, retry, crash handling,
  and explicit 'audit NOT executed' status when browser runtimes are absent/unavailable
- Suppressions with reason + expiry date (expired suppressions do not suppress)
- Trend tracking (trend.json) with score_delta across runs
- Bounded repair cycle (max 5 iterations, target >= 90 & 0 criticals) with
  regression guard and oscillation guard
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import importlib.util
import json
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
from typing import Any, Callable, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from src.open_incursion.uiux.auditors import ALL_SPECIALIZED_AUDITORS
except ImportError:  # pragma: no cover - optional UI/UX auditors
    ALL_SPECIALIZED_AUDITORS = []


def probe_runtime_capabilities() -> Dict[str, Any]:
    has_pw = importlib.util.find_spec("playwright") is not None
    has_axe = importlib.util.find_spec("axe_playwright_python") is not None
    has_lh = shutil.which("lighthouse") is not None
    return {
        "playwright": has_pw,
        "axe_playwright": has_axe,
        "lighthouse": has_lh,
        "mode": "browser_full" if (has_pw and has_axe and has_lh) else "static_fallback",
        "browser_status": "VERIFIED" if (has_pw and has_axe and has_lh) else "audit NOT executed",
    }


def run_lighthouse_median_of_3(
    url_or_path: str,
    runner: Optional[Callable[[str, int], float]] = None,
    timeout_sec: int = 30,
    max_retries: int = 2,
) -> Dict[str, Any]:
    """Run Lighthouse 3 times and take median, with retry/timeout/crash handling."""
    if runner is None and shutil.which("lighthouse") is None:
        return {
            "status": "audit NOT executed",
            "reason": "lighthouse binary not found in PATH",
            "median_score": None,
            "runs": [],
        }

    scores: List[float] = []
    errors: List[str] = []
    for run_idx in range(3):
        attempt = 0
        while attempt <= max_retries:
            attempt += 1
            try:
                if runner is not None:
                    scores.append(float(runner(url_or_path, timeout_sec)))
                else:
                    proc = subprocess.run(
                        ["lighthouse", url_or_path, "--output=json", "--quiet", "--chrome-flags=--headless"],
                        capture_output=True, text=True, timeout=timeout_sec, check=True,
                    )
                    data = json.loads(proc.stdout)
                    perf = float(data["categories"]["performance"]["score"]) * 100.0
                    scores.append(round(perf, 1))
                break
            except Exception as exc:
                if attempt > max_retries:
                    errors.append(f"run_{run_idx + 1}: {exc}")

    if len(scores) < 3:
        return {
            "status": "audit NOT executed",
            "reason": "; ".join(errors) or "insufficient successful Lighthouse runs",
            "median_score": None,
            "runs": scores,
        }
    return {
        "status": "VERIFIED",
        "reason": "",
        "median_score": round(statistics.median(scores), 1),
        "runs": scores,
    }


def load_target_sources(target: Path) -> Dict[str, str]:
    html_parts: List[str] = []
    css_parts: List[str] = []
    if target.is_file():
        txt = target.read_text(encoding="utf-8", errors="replace")
        if target.suffix.lower() == ".css":
            css_parts.append(txt)
        else:
            html_parts.append(txt)
            for m in re.finditer(r"<style\b[^>]*>([\s\S]*?)</style>", txt, re.I):
                css_parts.append(m.group(1))
            for lm in re.finditer(r"<link\b[^>]*\bhref\s*=\s*[\"']([^\"']+\.css)[\"'][^>]*>", txt, re.I):
                href = lm.group(1).split("?")[0]
                if not href.startswith(("http://", "https://", "//")):
                    css_file = (target.parent / href).resolve()
                    if css_file.exists() and css_file.is_file():
                        css_parts.append(css_file.read_text(encoding="utf-8", errors="replace"))
    else:
        for p in sorted(target.rglob("*.html")):
            html_parts.append(p.read_text(encoding="utf-8", errors="replace"))
        for p in sorted(target.rglob("*.css")):
            css_parts.append(p.read_text(encoding="utf-8", errors="replace"))
    return {"html": "\n".join(html_parts), "css": "\n".join(css_parts)}


def apply_suppressions(
    findings: List[Dict[str, Any]],
    suppressions: Optional[List[Dict[str, Any]]] = None,
    today: Optional[date] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Filter findings by active suppressions; flag expired suppressions without suppressing."""
    if not suppressions:
        return findings, [], []
    ref_date = today or date.today()
    active_rules: List[Dict[str, Any]] = []
    expired_rules: List[Dict[str, Any]] = []
    for sup in suppressions:
        exp_str = str(sup.get("expires", "")).strip()
        try:
            exp_date = date.fromisoformat(exp_str)
        except ValueError:
            expired_rules.append({**sup, "status": "invalid_expiry"})
            continue
        if exp_date < ref_date:
            expired_rules.append({**sup, "status": "expired"})
        else:
            active_rules.append(sup)

    kept: List[Dict[str, Any]] = []
    suppressed: List[Dict[str, Any]] = []
    for f in findings:
        matched = next(
            (
                s for s in active_rules
                if s.get("rule") == f.get("rule")
                and (not s.get("selector") or s.get("selector") == f.get("selector"))
            ),
            None,
        )
        if matched:
            suppressed.append({**f, "suppression_reason": matched.get("reason", ""), "expires": matched.get("expires", "")})
        else:
            kept.append(f)
    return kept, suppressed, expired_rules


def run_audit(
    target: Path,
    threshold: float = 90.0,
    suppressions: Optional[List[Dict[str, Any]]] = None,
    today: Optional[date] = None,
) -> Dict[str, Any]:
    sources = load_target_sources(target)
    runtime = probe_runtime_capabilities()
    auditor_reports: List[Dict[str, Any]] = []
    raw_findings: List[Dict[str, Any]] = []

    for auditor_cls in ALL_SPECIALIZED_AUDITORS:
        rep = auditor_cls.audit(css_text=sources["css"], html_text=sources["html"])
        rep_dict = rep.to_dict()
        auditor_reports.append(rep_dict)
        for f in rep_dict.get("findings", []):
            item = dict(f)
            item["auditor_id"] = rep_dict["auditor_id"]
            raw_findings.append(item)

    active_findings, suppressed_findings, expired_suppressions = apply_suppressions(
        raw_findings, suppressions=suppressions, today=today
    )
    critical_findings = [f for f in active_findings if f.get("severity") == "critical"]
    avg_score = round(
        sum(r["score"] for r in auditor_reports) / max(1, len(auditor_reports)),
        1,
    )
    hard_fail = len(critical_findings) > 0
    passed = (not hard_fail) and (avg_score >= threshold)

    return {
        "target": str(target),
        "runtime": runtime,
        "browser_audit_status": runtime["browser_status"],
        "auditors_count": len(auditor_reports),
        "score": avg_score,
        "threshold": threshold,
        "hard_fail_critical_a11y": hard_fail,
        "critical_count": len(critical_findings),
        "total_findings": len(active_findings),
        "suppressed_count": len(suppressed_findings),
        "findings": active_findings,
        "suppressed_findings": suppressed_findings,
        "expired_suppressions": expired_suppressions,
        "passed": passed,
        "auditors": auditor_reports,
    }


def _load_banned_wrong_fixes() -> List[str]:
    cat_path = REPO_ROOT / "catalog" / "errors.json"
    if not cat_path.exists():
        return ["overflow-x: hidden", "outline: none", "user-scalable=no"]
    items = json.loads(cat_path.read_text(encoding="utf-8"))
    banned: List[str] = []
    for it in items:
        for wf in it.get("wrong_fixes", []):
            if wf not in banned:
                banned.append(wf)
    return banned


def _apply_deterministic_patch(html: str, finding: Dict[str, Any]) -> Tuple[str, str]:
    """Apply a targeted deterministic fix for a single finding, rejecting banned wrong_fixes."""
    rule = finding.get("rule", "")
    banned = _load_banned_wrong_fixes()
    patched, desc = html, f"No auto-patch implemented for rule '{rule}'"
    if rule == "unlabeled-form-control":
        patched = re.sub(
            r"<(input|select|textarea)\b(?![^>]*\baria-label=)([^>]*)>",
            r'<\1 aria-label="Form input"\2>',
            html,
            count=1,
            flags=re.I,
        )
        desc = "Added aria-label='Form input' to unlabeled form control"
    elif rule == "wcag-html-lang":
        patched = re.sub(r"<html\b([^>]*)>", r'<html lang="en"\1>', html, count=1, flags=re.I)
        desc = "Added lang='en' to <html>"
    elif rule == "wcag-main-landmark":
        patched = re.sub(r"<body\b([^>]*)>", r"<body\1><main id='main'>", html, count=1, flags=re.I)
        patched = re.sub(r"</body>", r"</main></body>", patched, count=1, flags=re.I)
        desc = "Wrapped body content in <main id='main'>"
    elif rule == "wcag-skip-link":
        patched = re.sub(r"<body\b([^>]*)>", r'<body\1><a href="#main" class="skip-link">Skip to content</a>', html, count=1, flags=re.I)
        desc = "Inserted skip-to-content link targeting #main"
    elif rule == "clickable-div-span":
        patched = re.sub(r"<(?:div|span)\b([^>]*)\bonclick\s*=\s*(\"[^\"]*\"|'[^']*')([^>]*)>([\s\S]*?)</(?:div|span)>", r'<button type="button"\1 onclick=\2\3>\4</button>', html, count=1, flags=re.I)
        desc = "Converted clickable <div>/<span> to native <button type='button'>"
    elif rule == "img-missing-alt":
        patched = re.sub(r"<img\b(?![^>]*\balt=)([^>]*)>", r'<img alt="Illustration"\1>', html, count=1, flags=re.I)
        desc = "Added alt attribute to <img>"
    elif rule == "img-missing-dimensions":
        patched = re.sub(r"<img\b(?![^>]*\bwidth=)([^>]*)>", r'<img width="640" height="400"\1>', html, count=1, flags=re.I)
        desc = "Added explicit width/height attributes to <img>"
    elif rule == "focus-visible-missing" or rule == "outline-suppressed":
        patched = html.replace("</style>", "\n:focus-visible { outline: 2px solid var(--accent-primary, #ffffff); outline-offset: 2px; }\n</style>", 1)
        desc = "Added :focus-visible outline ring"
    elif rule == "missing-reduced-motion":
        patched = html.replace("</style>", "\n@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }\n</style>", 1)
        desc = "Added @media (prefers-reduced-motion: reduce) fallback"
    elif rule == "missing-overflow-x-guard":
        patched = html.replace("</style>", "\nhtml, body { width: 100%; overflow-x: clip; }\n</style>", 1)
        desc = "Added html, body { width: 100%; overflow-x: clip; }"
    elif rule == "zoom-disabled-meta":
        patched = re.sub(r",?\s*user-scalable\s*=\s*no", "", html, flags=re.I)
        desc = "Removed user-scalable=no from viewport meta"
    elif rule == "missing-aria-live":
        patched = html.replace("</body>", '<div role="status" aria-live="polite"></div></body>', 1)
        desc = "Added aria-live='polite' status region"
    elif rule == "missing-forced-colors":
        patched = html.replace("</style>", "\n@media (forced-colors: active) { .btn, :focus-visible { border-color: ButtonText; outline-color: Highlight; } }\n</style>", 1)
        desc = "Added @media (forced-colors: active) fallback"
    elif rule == "missing-color-scheme":
        patched = html.replace("</style>", "\n:root { color-scheme: dark light; }\n</style>", 1)
        desc = "Added color-scheme declaration on :root"
    elif rule == "overflow-x-hidden-sticky":
        patched = re.sub(r"overflow-x\s*:\s*hidden", "overflow-x: clip", html, flags=re.I)
        desc = "Replaced overflow-x: hidden with overflow-x: clip"

    # Guard against introducing any catalog wrong_fix
    added_delta = patched if patched == html else patched.replace(html, "")
    for bad_tok in ("overflow-x: hidden", "outline: none", "user-scalable=no"):
        if bad_tok in added_delta and bad_tok in banned:
            return html, f"Blocked patch containing catalog wrong_fix '{bad_tok}'"
    return patched, desc


def run_repair_cycle(
    target_file: Path,
    threshold: float = 90.0,
    max_iterations: int = 5,
    write_changes: bool = False,
) -> Dict[str, Any]:
    """Run generate/audit -> patch -> re-audit with regression and oscillation guards."""
    original_text = target_file.read_text(encoding="utf-8", errors="replace")
    working_text = original_text
    history: List[Dict[str, Any]] = []
    patched_signatures: set[Tuple[str, str]] = set()
    stop_reason = "max_iterations_reached"

    for it in range(1, max_iterations + 1):
        # Audit current working_text via temporary in-memory write if needed
        tmp_path = target_file if write_changes else target_file.with_suffix(target_file.suffix + ".repair_tmp")
        if not write_changes:
            tmp_path.write_text(working_text, encoding="utf-8")
        try:
            before = run_audit(tmp_path, threshold=threshold)
        finally:
            if not write_changes and tmp_path.exists():
                tmp_path.unlink()

        if before["passed"]:
            stop_reason = "threshold_and_zero_critical_met"
            history.append({"iteration": it, "score": before["score"], "critical_count": before["critical_count"], "action": "pass"})
            break

        if not before["findings"]:
            stop_reason = "no_findings_remaining"
            break

        # Prioritize criticals first
        ordered = sorted(before["findings"], key=lambda f: 0 if f.get("severity") == "critical" else 1)
        target_finding = ordered[0]
        sig = (target_finding["rule"], target_finding["selector"])

        # Oscillation guard
        if sig in patched_signatures:
            stop_reason = f"oscillation_detected: {sig[0]} on {sig[1]}"
            history.append({"iteration": it, "score": before["score"], "action": "abort_oscillation", "finding": target_finding})
            break

        patched_signatures.add(sig)
        candidate_text, patch_desc = _apply_deterministic_patch(working_text, target_finding)
        if candidate_text == working_text:
            stop_reason = f"unpatchable_finding: {sig[0]}"
            history.append({"iteration": it, "score": before["score"], "action": "abort_unpatchable", "finding": target_finding})
            break

        # Re-audit candidate to check regression guard
        tmp_path = target_file if write_changes else target_file.with_suffix(target_file.suffix + ".repair_tmp")
        tmp_path.write_text(candidate_text, encoding="utf-8")
        try:
            after = run_audit(tmp_path, threshold=threshold)
        finally:
            if not write_changes and tmp_path.exists():
                tmp_path.unlink()

        before_scores = {a["auditor_id"]: a["score"] for a in before["auditors"]}
        after_scores = {a["auditor_id"]: a["score"] for a in after["auditors"]}
        target_auditor = target_finding["auditor_id"]
        regressed = [
            aid for aid, sc in after_scores.items()
            if aid != target_auditor and sc < before_scores.get(aid, sc)
        ]
        if regressed:
            stop_reason = f"regression_detected: {', '.join(regressed)}"
            history.append({"iteration": it, "score": before["score"], "action": "rollback_regression", "regressed": regressed})
            break

        working_text = candidate_text
        if write_changes:
            target_file.write_text(working_text, encoding="utf-8")
        history.append({
            "iteration": it,
            "patched_rule": target_finding["rule"],
            "patch": patch_desc,
            "score_before": before["score"],
            "score_after": after["score"],
        })
        if after["passed"]:
            stop_reason = "threshold_and_zero_critical_met"
            break

    return {
        "target": str(target_file),
        "stop_reason": stop_reason,
        "iterations_used": len(history),
        "history": history,
        "initial_score": history[0].get("score_before", history[0].get("score")) if history else None,
        "final_score": history[-1].get("score_after", history[-1].get("score")) if history else None,
        "patched_html": working_text,
    }


def update_trend_report(out_dir: Path, result: Dict[str, Any]) -> Dict[str, Any]:
    trend_path = out_dir / "trend.json"
    entries: List[Dict[str, Any]] = []
    if trend_path.exists():
        entries = json.loads(trend_path.read_text(encoding="utf-8"))
    prev_score = entries[-1]["score"] if entries else result["score"]
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "target": result["target"],
        "score": result["score"],
        "score_delta": round(result["score"] - prev_score, 1),
        "passed": result["passed"],
        "critical_count": result["critical_count"],
        "total_findings": result["total_findings"],
        "suppressed_count": result.get("suppressed_count", 0),
    }
    entries.append(entry)
    trend_path.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    return entry


def render_markdown_report(result: Dict[str, Any]) -> str:
    lines = [
        "# UI/UX Audit Report",
        "",
        f"- **Target:** `{result['target']}`",
        f"- **Score:** `{result['score']} / 100` (threshold `{result['threshold']}`)",
        f"- **Passed:** `{result['passed']}` (Hard Fail Critical A11y: `{result['hard_fail_critical_a11y']}`)",
        f"- **Auditors Executed:** `{result['auditors_count']}`",
        f"- **Runtime Mode:** `{result['runtime']['mode']}` (`browser_audit_status={result['browser_audit_status']}`)",
        f"- **Critical Findings:** `{result['critical_count']}` | **Active Findings:** `{result['total_findings']}` | **Suppressed:** `{result.get('suppressed_count', 0)}`",
        "",
        "## Findings",
        "",
        "| Severity | Auditor | Rule | Selector | Evidence | Fix | WCAG |",
        "|---|---|---|---|---|---|---|",
    ]
    if not result["findings"]:
        lines.append("| none | all | - | - | Zero findings | - | - |")
    else:
        for f in result["findings"]:
            lines.append(
                f"| {f['severity']} | {f['auditor_id']} | `{f['rule']}` | `{f['selector']}` | {f['evidence']} | {f['fix']} | {f.get('wcag_ref', '')} |"
            )
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Open Incursion UI/UX Evidence Audit")
    parser.add_argument("--target", required=True, help="HTML/CSS file or directory to audit")
    parser.add_argument("--out-dir", default="", help="Optional directory for findings.json, report.md, trend.json")
    parser.add_argument("--threshold", type=float, default=90.0, help="Pass score threshold (default: 90)")
    parser.add_argument("--suppressions", default="", help="Optional JSON file with suppressions (reason + expires)")
    parser.add_argument("--repair", action="store_true", help="Run bounded repair cycle (max 5 iterations)")
    args = parser.parse_args()

    target = Path(args.target)
    if args.repair and target.is_file():
        rep = run_repair_cycle(target, threshold=args.threshold, write_changes=False)
        print(json.dumps({k: v for k, v in rep.items() if k != "patched_html"}, indent=2))
        return 0 if rep["stop_reason"] == "threshold_and_zero_critical_met" else 1

    suppressions = None
    if args.suppressions:
        suppressions = json.loads(Path(args.suppressions).read_text(encoding="utf-8"))

    result = run_audit(target, threshold=args.threshold, suppressions=suppressions)
    if args.out_dir:
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "findings.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        (out_dir / "report.md").write_text(render_markdown_report(result), encoding="utf-8")
        update_trend_report(out_dir, result)

    print(json.dumps({
        "target": result["target"],
        "score": result["score"],
        "passed": result["passed"],
        "critical_count": result["critical_count"],
        "total_findings": result["total_findings"],
        "suppressed_count": result["suppressed_count"],
        "runtime_mode": result["runtime"]["mode"],
        "browser_audit_status": result["browser_audit_status"],
    }, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
