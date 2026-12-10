"""Upgrade Discovery: scans workspace for deprecated APIs, missing tests, doc/version drift, and risks."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class UpgradeOpportunity:
    opportunity_id: str
    category: str  # deprecated_api, missing_tests, version_drift, doc_inconsistency, security_risk
    title: str
    description: str
    affected_files: List[str] = field(default_factory=list)
    priority: str = "P2"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "opportunity_id": self.opportunity_id,
            "category": self.category,
            "title": self.title,
            "description": self.description,
            "affected_files": list(self.affected_files),
            "priority": self.priority,
        }


class UpgradeDiscovery:
    """Inspects an OpenClone/software repository to identify concrete upgrade opportunities."""

    DEPRECATED_RE = re.compile(r"datetime\.utcnow\s*\(")

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()

    def scan(self) -> List[UpgradeOpportunity]:
        opportunities: List[UpgradeOpportunity] = []
        idx = 1

        # 1. Deprecated Python APIs
        deprecated_hits: List[str] = []
        src_dir = self.workspace_root / "src"
        if src_dir.is_dir():
            for py_file in src_dir.rglob("*.py"):
                if "__pycache__" in py_file.parts:
                    continue
                try:
                    text = py_file.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue
                if self.DEPRECATED_RE.search(text):
                    deprecated_hits.append(py_file.relative_to(self.workspace_root).as_posix())
        if deprecated_hits:
            opportunities.append(
                UpgradeOpportunity(
                    opportunity_id=f"UPG-{idx:03d}",
                    category="deprecated_api",
                    title="Replace deprecated datetime.utcnow() calls",
                    description="datetime.utcnow() is deprecated in modern Python; migrate to datetime.now(timezone.utc).",
                    affected_files=deprecated_hits,
                    priority="P3",
                )
            )
            idx += 1

        # 2. Missing tests check
        tests_dir = self.workspace_root / "tests"
        if not tests_dir.is_dir() or not any(tests_dir.glob("test_*.py")):
            opportunities.append(
                UpgradeOpportunity(
                    opportunity_id=f"UPG-{idx:03d}",
                    category="missing_tests",
                    title="Add automated pytest test suite",
                    description="No test_*.py files found under tests/.",
                    affected_files=["tests/"],
                    priority="P1",
                )
            )
            idx += 1

        # 3. Version consistency check
        version_file = self.workspace_root / "VERSION"
        pyproject_file = self.workspace_root / "pyproject.toml"
        if version_file.is_file() and pyproject_file.is_file():
            ver = version_file.read_text(encoding="utf-8").strip()
            py_txt = pyproject_file.read_text(encoding="utf-8", errors="ignore")
            if f'version = "{ver}"' not in py_txt:
                opportunities.append(
                    UpgradeOpportunity(
                        opportunity_id=f"UPG-{idx:03d}",
                        category="version_drift",
                        title="Synchronize VERSION and pyproject.toml",
                        description=f"VERSION ({ver}) differs from pyproject.toml version.",
                        affected_files=["VERSION", "pyproject.toml"],
                        priority="P2",
                    )
                )
                idx += 1

        return opportunities
