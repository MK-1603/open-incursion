"""Harness quality evaluation bridge integrating src.openclone.quality.evaluator."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.quality.evaluator import QualityEvaluationReport, QualityEvaluator


class HarnessQualityGate:
    """Bridges existing QualityEvaluator into Harness execution gating."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()

    def evaluate(
        self,
        set_d_blueprint: Optional[Dict[str, Any]] = None,
        tasks: Optional[List[Dict[str, Any]]] = None,
        test_results: Optional[Dict[str, Any]] = None,
        system_design_report: Optional[Dict[str, Any]] = None,
        ledger_verified: bool = True,
        open_findings: Optional[List[Dict[str, Any]]] = None,
    ) -> QualityEvaluationReport:
        evaluator = QualityEvaluator()
        return evaluator.evaluate(
            set_d_blueprint=set_d_blueprint,
            tasks=tasks,
            test_results=test_results,
            system_design_report=system_design_report,
            ledger_verified=ledger_verified,
            open_findings=open_findings,
        )
