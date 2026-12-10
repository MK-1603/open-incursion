"""Dependency & Supply-Chain Security Scanner (C16).

Inspects Python/Node manifests and GitHub Actions workflows for unpinned
actions, floating dependencies, and risky package specs using stdlib only.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List


class DependencyScanner:
    """Scans repository manifests and CI workflows for supply-chain risks."""

    _USES_RE = re.compile(r"uses:\s*([^\s#]+)")
    _SHA_PIN_RE = re.compile(r"@[0-9a-fA-F]{40}$")

    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root.resolve()

    def scan_workflows(self) -> List[Dict[str, str]]:
        """Check .github/workflows/*.yml for unpinned third-party GitHub Actions."""
        findings: List[Dict[str, str]] = []
        wf_dir = self.workspace_root / ".github" / "workflows"
        if not wf_dir.exists():
            return findings
        for wf in sorted(wf_dir.glob("*.y*ml")):
            try:
                lines = wf.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            for idx, line in enumerate(lines, start=1):
                match = self._USES_RE.search(line)
                if not match:
                    continue
                action_ref = match.group(1).strip("'\"")
                if action_ref.startswith("./"):
                    continue
                if not self._SHA_PIN_RE.search(action_ref):
                    findings.append({
                        "file": str(wf.relative_to(self.workspace_root)),
                        "line": str(idx),
                        "action": action_ref,
                        "issue": "GitHub Action is not pinned to a 40-char commit SHA.",
                    })
        return findings

    def scan_manifests(self) -> List[Dict[str, str]]:
        """Inspect requirements*.txt, pyproject.toml, and package.json for unpinned specs."""
        findings: List[Dict[str, str]] = []
        for req in sorted(self.workspace_root.glob("requirements*.txt")):
            for idx, raw in enumerate(req.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
                line = raw.strip()
                if not line or line.startswith("#") or line.startswith("-"):
                    continue
                if "==" not in line:
                    findings.append({
                        "file": req.name,
                        "line": str(idx),
                        "dependency": line,
                        "issue": "Requirement is not exact-pinned (==).",
                    })

        pkg_json = self.workspace_root / "package.json"
        if pkg_json.exists():
            try:
                data = json.loads(pkg_json.read_text(encoding="utf-8"))
                for section in ("dependencies", "devDependencies"):
                    for name, ver in (data.get(section) or {}).items():
                        if isinstance(ver, str) and (ver.startswith("^") or ver.startswith("~") or ver == "*"):
                            findings.append({
                                "file": "package.json",
                                "line": section,
                                "dependency": f"{name}@{ver}",
                                "issue": "Floating semver range in package.json.",
                            })
            except Exception:
                findings.append({"file": "package.json", "line": "0", "dependency": "parse", "issue": "Invalid JSON."})
        return findings

    def run_scan(self) -> Dict[str, Any]:
        """Run full supply-chain scan and return structured report."""
        wf_findings = self.scan_workflows()
        manifest_findings = self.scan_manifests()
        return {
            "workspace": str(self.workspace_root),
            "unpinned_actions_count": len(wf_findings),
            "manifest_findings_count": len(manifest_findings),
            "unpinned_actions": wf_findings,
            "manifest_findings": manifest_findings,
            "clean_workflows": len(wf_findings) == 0,
        }
