"""Requirement Traceability Engine for OpenClone."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from src.openclone.engineering.docs.models import RequirementTrace

logger = logging.getLogger("openclone.engineering.docs.tracer")


class RequirementTracer:
    """Traces requirements (FR-xxx) to implementation source files and test functions."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()

    def parse_requirements_from_prd(self, prd_path: Optional[Path] = None) -> List[RequirementTrace]:
        """Extract all requirements declared in PRD.md."""
        if prd_path:
            target_path = (self.workspace_root / prd_path).resolve()
        else:
            docs_prd = self.workspace_root / "docs" / "PRD.md"
            root_prd = self.workspace_root / "PRD.md"
            target_path = docs_prd if docs_prd.is_file() else root_prd

        if not target_path.is_file():
            logger.warning(f"PRD not found at {target_path}")
            return []

        content = target_path.read_text(encoding="utf-8", errors="ignore")
        # Match lines like: - **FR-001: User Registration** - Priority: HIGH
        pattern = re.compile(r"\b(FR-[0-9]{3,})[:\s*]+([^\n\r]+)", re.IGNORECASE)
        matches = pattern.findall(content)

        traces: List[RequirementTrace] = []
        for match in matches:
            req_id = match[0].upper()
            title = match[1].strip().strip("*").strip()
            
            # Extract priority if specified
            priority = "MEDIUM"
            if "CRITICAL" in title.upper():
                priority = "CRITICAL"
            elif "HIGH" in title.upper():
                priority = "HIGH"
            elif "LOW" in title.upper():
                priority = "LOW"

            traces.append(
                RequirementTrace(
                    req_id=req_id,
                    title=title,
                    source_doc=str(target_path.relative_to(self.workspace_root) if target_path.is_relative_to(self.workspace_root) else target_path),
                    priority=priority,
                )
            )

        return traces

    def trace_codebase(
        self,
        requirements: List[RequirementTrace],
        src_dir: Optional[Path] = None,
        test_dir: Optional[Path] = None,
    ) -> List[RequirementTrace]:
        """Scan source files and test files to map implementations and tests to requirements."""
        resolved_src = (self.workspace_root / (src_dir or Path("src"))).resolve()
        resolved_tests = (self.workspace_root / (test_dir or Path("tests"))).resolve()

        req_map = {r.req_id: r for r in requirements}
        all_ids = list(req_map.keys())

        # 1. Scan source code
        if resolved_src.is_dir():
            for f in resolved_src.glob("**/*"):
                if f.is_file() and f.suffix in {".py", ".ts", ".js", ".tsx", ".jsx", ".go", ".rs"}:
                    try:
                        content = f.read_text(encoding="utf-8", errors="ignore")
                        for req_id in all_ids:
                            if req_id in content or req_id.lower() in content:
                                rel_path = str(f.relative_to(self.workspace_root))
                                if rel_path not in req_map[req_id].implementation_files:
                                    req_map[req_id].implementation_files.append(rel_path)
                                    req_map[req_id].is_implemented = True
                    except Exception as e:
                        logger.debug(f"Failed to read file {f}: {e}")

        # 2. Scan test code
        if resolved_tests.is_dir():
            for f in resolved_tests.glob("**/*"):
                if f.is_file() and f.suffix in {".py", ".ts", ".js", ".tsx"}:
                    try:
                        content = f.read_text(encoding="utf-8", errors="ignore")
                        for req_id in all_ids:
                            if req_id in content or req_id.lower().replace("-", "_") in content:
                                # Look for test function names
                                test_funcs = re.findall(rf"def\s+(test_[a-zA-Z0-9_]*{re.escape(req_id.lower().replace('-', '_'))}[a-zA-Z0-9_]*)", content)
                                if not test_funcs:
                                    test_funcs = [f.name]
                                for tf in test_funcs:
                                    if tf not in req_map[req_id].test_functions:
                                        req_map[req_id].test_functions.append(tf)
                                        req_map[req_id].is_tested = True
                    except Exception as e:
                        logger.debug(f"Failed to read test file {f}: {e}")

        return list(req_map.values())

    def generate_traceability_matrix(
        self,
        prd_path: Optional[Path] = None,
        src_dir: Optional[Path] = None,
        test_dir: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Generate complete traceability report."""
        reqs = self.parse_requirements_from_prd(prd_path)
        traced = self.trace_codebase(reqs, src_dir=src_dir, test_dir=test_dir)

        total = len(traced)
        implemented = sum(1 for r in traced if r.is_implemented)
        tested = sum(1 for r in traced if r.is_tested)

        return {
            "total_requirements": total,
            "implemented_count": implemented,
            "implementation_coverage_pct": round((implemented / total * 100), 1) if total > 0 else 0.0,
            "tested_count": tested,
            "test_coverage_pct": round((tested / total * 100), 1) if total > 0 else 0.0,
            "requirements": [r.to_dict() for r in traced],
            "unimplemented_requirements": [r.req_id for r in traced if not r.is_implemented],
            "untested_requirements": [r.req_id for r in traced if not r.is_tested],
        }
