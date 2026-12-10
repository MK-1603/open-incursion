"""MK Framework Bridge connecting all EngineeringRegistry departments to canonical methodologies, workflows, and gates."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.engineering.ecosystem_registry import EngineeringRegistry
from src.openclone.quality.evaluator import QualityEvaluator


class MKFrameworkBridge:
    """Provides MK methodologies, workflows, governance, and quality gates to every department without duplication."""

    CANONICAL_METHODOLOGIES = (
        "6-Phase Engineering Lifecycle (Inception -> Brand/Tokens -> Package -> Implement -> Verify -> Release)",
        "Bounded Agent Loop (PLAN -> EXECUTE -> OBSERVE -> TEST -> ANALYZE -> REPAIR -> REVERIFY)",
        "Zero-Trust Evidence Governance (Digest Approval + Hash-Chained Ledger)",
    )

    def __init__(self, workspace_root: Optional[Path] = None, registry: Optional[EngineeringRegistry] = None) -> None:
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        self.registry = registry or EngineeringRegistry()
        self.evaluator = QualityEvaluator()

    def get_standards_for_department(self, department_id: str) -> Dict[str, Any]:
        dept = self.registry.get(department_id)
        if not dept:
            raise KeyError(f"Department '{department_id}' is not registered.")
        return {
            "department_id": dept.department_id,
            "pillar": dept.pillar,
            "methodologies": list(self.CANONICAL_METHODOLOGIES),
            "workflows": ["WF-001", "WF-009", "WF-010", "WF-014"],
            "quality_gate": "QualityEvaluator (7-dimension weighted gate)",
            "governance": "AGENTS.md + OPENCLONE-RULEBOOK.md",
            "evaluation_criteria": list(dept.evaluation_criteria),
            "dependencies": self.registry.resolve_dependencies(department_id),
        }

    def list_workflows(self) -> List[str]:
        wf_dir = self.workspace_root / "framework" / "workflows"
        if wf_dir.is_dir():
            return sorted(p.name for p in wf_dir.glob("WF-*.md"))
        return ["WF-001", "WF-009", "WF-010", "WF-014"]

    def select_methodology(
        self,
        *,
        domain: str = "general",
        concept: str = "web_app",
        compliance_level: str = "standard",
        team_size: int = 4,
        continuous_delivery: bool = True,
    ) -> Dict[str, Any]:
        """Select an adaptive engineering methodology combination from project characteristics."""
        d = domain.lower()
        c = concept.lower()
        comp = compliance_level.lower()
        practices: List[str] = []

        if comp in ("high", "regulated") or d in ("healthcare", "finance", "government"):
            primary = "Spiral + Waterfall Gates"
            practices.extend(["Spiral", "Waterfall", "Continuous Verification"])
        elif c in ("embedded", "iot"):
            primary = "Iterative + Incremental"
            practices.extend(["Iterative", "Incremental", "Gate Reviews"])
        elif team_size <= 3:
            primary = "Kanban + Incremental"
            practices.extend(["Kanban", "Incremental"])
        else:
            primary = "Agile (Scrum)"
            practices.extend(["Agile", "Scrum", "Iterative"])

        if continuous_delivery:
            practices.extend(["DevOps", "Continuous Delivery"])

        return {
            "primary_methodology": primary,
            "practices": list(dict.fromkeys(practices)),
            "domain": domain,
            "concept": concept,
            "compliance_level": compliance_level,
            "gates_required": ["PRD/Architecture Review", "Human Approval Gate", "Release Gate"],
        }

    def integration_boundary(self) -> Dict[str, Any]:
        """Report the explicit MK Framework integration boundary without inventing external specs."""
        return {
            "bridge_status": "IMPLEMENTED",
            "local_departments_linked": len(self.registry.list_departments()) if hasattr(self.registry, "list_departments") else 20,
            "external_mk_spec_bundled": False,
            "note": "Integrates OpenClone's 20 departments, QualityEvaluator, and governance workflows; external MK artifacts outside the repo remain behind this boundary.",
        }
