"""Documentation Drift Synchronizer for OpenClone Architecture Documentation."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.engineering.docs.models import CanonicalDocType, DriftReport, DriftSeverity

logger = logging.getLogger("openclone.engineering.docs.synchronizer")


class DocumentationSynchronizer:
    """Detects drift between live codebase implementations and canonical architecture documents."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()

    def detect_api_drift(self, api_doc_path: Optional[Path] = None, src_dir: Optional[Path] = None) -> List[DriftReport]:
        """Detect drift between API.md endpoints and actual codebase routes."""
        resolved_doc = (self.workspace_root / (api_doc_path or Path("API.md"))).resolve()
        resolved_src = (self.workspace_root / (src_dir or Path("src"))).resolve()

        reports: List[DriftReport] = []
        if not resolved_doc.is_file():
            return [
                DriftReport(
                    doc_type=CanonicalDocType.API,
                    drift_type="MISSING_DOCUMENT",
                    expected="API.md",
                    actual="None",
                    severity=DriftSeverity.BLOCKER,
                    suggested_fix="Create API.md using the standard template.",
                )
            ]

        # 1. Parse declared endpoints from API.md
        doc_content = resolved_doc.read_text(encoding="utf-8", errors="ignore")
        declared_endpoints = set(re.findall(r"(GET|POST|PUT|PATCH|DELETE)\s+([/a-zA-Z0-9_{}-]+)", doc_content))

        # 2. Extract actual routes from source files (FastAPI / Express / Flask pattern matching)
        actual_routes = set()
        if resolved_src.is_dir():
            for f in resolved_src.glob("**/*"):
                if f.is_file() and f.suffix in {".py", ".ts", ".js"}:
                    try:
                        content = f.read_text(encoding="utf-8", errors="ignore")
                        # Python: @app.get("/path"), @router.post("/path")
                        py_routes = re.findall(r"@(?:app|router)\.(get|post|put|patch|delete)\(\s*[\"']([^\"']+)[\"']", content, re.IGNORECASE)
                        for m, p in py_routes:
                            actual_routes.add((m.upper(), p))
                        # Node/Express: app.get("/path", ...), router.post("/path", ...)
                        js_routes = re.findall(r"(?:app|router)\.(get|post|put|patch|delete)\(\s*[\"']([^\"']+)[\"']", content, re.IGNORECASE)
                        for m, p in js_routes:
                            actual_routes.add((m.upper(), p))
                    except Exception as e:
                        logger.debug(f"Failed to scan {f}: {e}")

        # Check for implemented routes missing from API.md
        for m, p in actual_routes:
            if (m, p) not in declared_endpoints:
                reports.append(
                    DriftReport(
                        doc_type=CanonicalDocType.API,
                        drift_type="UNDOCUMENTED_ROUTE",
                        expected="Documented in API.md",
                        actual=f"{m} {p}",
                        severity=DriftSeverity.WARNING,
                        suggested_fix=f"Add `{m} {p}` endpoint specification to API.md",
                    )
                )

        # Check for declared routes missing implementation
        for m, p in declared_endpoints:
            if actual_routes and (m, p) not in actual_routes:
                reports.append(
                    DriftReport(
                        doc_type=CanonicalDocType.API,
                        drift_type="UNIMPLEMENTED_ROUTE",
                        expected=f"Controller implementation for {m} {p}",
                        actual="Missing in codebase",
                        severity=DriftSeverity.INFO,
                        suggested_fix=f"Implement controller handling `{m} {p}` or update API.md",
                    )
                )

        return reports

    def detect_database_drift(self, db_doc_path: Optional[Path] = None, src_dir: Optional[Path] = None) -> List[DriftReport]:
        """Detect drift between DATABASE.md entity definitions and actual codebase models."""
        resolved_doc = (self.workspace_root / (db_doc_path or Path("DATABASE.md"))).resolve()
        resolved_src = (self.workspace_root / (src_dir or Path("src"))).resolve()

        reports: List[DriftReport] = []
        if not resolved_doc.is_file():
            return [
                DriftReport(
                    doc_type=CanonicalDocType.DATABASE,
                    drift_type="MISSING_DOCUMENT",
                    expected="DATABASE.md",
                    actual="None",
                    severity=DriftSeverity.BLOCKER,
                    suggested_fix="Create DATABASE.md using the standard template.",
                )
            ]

        # 1. Parse declared tables from DATABASE.md
        doc_content = resolved_doc.read_text(encoding="utf-8", errors="ignore")
        declared_tables = set(re.findall(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z0-9_]+)", doc_content, re.IGNORECASE))
        if not declared_tables:
            # Also try markdown table headers or bullet definitions
            declared_tables = set(re.findall(r"###\s+Table:\s*([a-zA-Z0-9_]+)", doc_content, re.IGNORECASE))

        # 2. Extract actual ORM model class names
        actual_models = set()
        if resolved_src.is_dir():
            for f in resolved_src.glob("**/*"):
                if f.is_file() and f.suffix in {".py", ".ts", ".prisma"}:
                    try:
                        content = f.read_text(encoding="utf-8", errors="ignore")
                        # Prisma: model User { ... }
                        prisma_models = re.findall(r"model\s+([a-zA-Z0-9_]+)\s*\{", content)
                        for pm in prisma_models:
                            actual_models.add(pm.lower())
                        # SQLAlchemy / SQLModel: __tablename__ = "users"
                        sqla_tables = re.findall(r"__tablename__\s*=\s*[\"']([a-zA-Z0-9_]+)[\"']", content)
                        for st in sqla_tables:
                            actual_models.add(st.lower())
                    except Exception as e:
                        logger.debug(f"Failed to scan {f}: {e}")

        # Check for models in code not in DATABASE.md
        for model in actual_models:
            if declared_tables and model not in {t.lower() for t in declared_tables}:
                reports.append(
                    DriftReport(
                        doc_type=CanonicalDocType.DATABASE,
                        drift_type="UNDOCUMENTED_MODEL",
                        expected="Documented in DATABASE.md",
                        actual=f"Model table '{model}' found in code",
                        severity=DriftSeverity.WARNING,
                        suggested_fix=f"Add table '{model}' specification to DATABASE.md",
                    )
                )

        return reports

    def audit_workspace_drift(self) -> Dict[str, Any]:
        """Run complete documentation drift audit."""
        api_drifts = self.detect_api_drift()
        db_drifts = self.detect_database_drift()

        total_drifts = len(api_drifts) + len(db_drifts)
        blockers = sum(1 for d in api_drifts + db_drifts if d.severity == DriftSeverity.BLOCKER)

        return {
            "status": "PASS" if blockers == 0 else "FAIL",
            "total_drifts_detected": total_drifts,
            "blockers_count": blockers,
            "api_drift_reports": [d.to_dict() for d in api_drifts],
            "database_drift_reports": [d.to_dict() for d in db_drifts],
        }
