"""Engineering Gap Analysis Engine comparing project requirements vs inspected workspace capabilities."""
from __future__ import annotations

import enum
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.engineering.task_routing import TaskRoutingResult
from src.openclone.engineering.validation import EngineeringCapabilityValidator, ValidationCheckResult
from src.openclone.reverse_engineering.engine import ReverseEngineeringEngine
from src.openclone.reverse_engineering.models import ExecutionLevel


class GapSeverity(str, enum.Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


@dataclass
class EngineeringGapItem:
    gap_id: str
    category: str  # role, skill, technology, tool, agent, testing, security, documentation, integration
    severity: GapSeverity
    title: str
    evidence: str
    recommendation: str

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["severity"] = self.severity.value
        return d


class EngineeringGapAnalyzer:
    """Compares actual project inspection evidence against target engineering requirements."""

    def __init__(self, validator: Optional[EngineeringCapabilityValidator] = None):
        self.validator = validator or EngineeringCapabilityValidator()

    def analyze_gaps(
        self,
        workspace_root: Path,
        routing: TaskRoutingResult,
        validation: Optional[ValidationCheckResult] = None,
    ) -> Dict[str, Any]:
        ws = Path(workspace_root).resolve()
        val = validation or self.validator.validate_routing_plan(routing)
        gaps: List[EngineeringGapItem] = []
        idx = 1

        def add_gap(cat: str, sev: GapSeverity, title: str, evidence: str, rec: str) -> None:
            nonlocal idx
            gaps.append(EngineeringGapItem(f"GAP-{idx:03d}", cat, sev, title, evidence, rec))
            idx += 1

        for mr in val.missing_roles:
            add_gap("role", GapSeverity.HIGH, f"Missing Role: {mr}", "Absent from EngineeringRoleRegistry", f"Register or propose '{mr}' via RegistryEvolutionManager.")
        for ms in val.missing_skills:
            add_gap("skill", GapSeverity.HIGH, f"Missing Skill: {ms}", "Absent from EngineeringSkillRegistry", f"Add skill definition for '{ms}' before execution.")
        for mt in val.unsupported_technologies:
            add_gap("technology", GapSeverity.MEDIUM, f"Unsupported Technology: {mt}", "Absent from TechnologyCatalogRegistry", f"Evaluate and register compatibility metadata for '{mt}'.")
        for tl in val.unavailable_tools:
            add_gap("tool", GapSeverity.HIGH, f"Unavailable Tool: {tl}", "Live availability check failed", f"Install or verify runtime tool '{tl}'.")
        for ua in val.unmapped_agents:
            add_gap("agent", GapSeverity.CRITICAL, f"Unmapped Agent Role: {ua}", "No agent supports role", f"Map a specialist agent to role '{ua}'.")

        # Inspect actual codebase when workspace exists with files
        rev_summary: Dict[str, Any] = {}
        if ws.exists() and ws.is_dir():
            rev = ReverseEngineeringEngine(ws).analyze(ExecutionLevel.LEVEL_1_STATIC)
            rev_summary = rev.to_dict()
            if rev.total_files > 0:
                if rev.quality.total_test_files == 0:
                    add_gap("testing", GapSeverity.CRITICAL, "Missing Automated Test Suite", f"Analyzed {rev.total_files} files ({rev.total_loc} LOC) with 0 test files.", "Establish pytest/unit test harness immediately.")
                for sf in rev.security_findings:
                    add_gap("security", GapSeverity.CRITICAL if sf.severity == "CRITICAL" else GapSeverity.HIGH, sf.description, f"{sf.path}:{sf.line}", "Remediate credential exposure or unsafe execution call.")
                has_readme = (ws / "README.md").exists()
                if not has_readme:
                    add_gap("documentation", GapSeverity.LOW, "Missing Project README.md", "No README.md at repository root.", "Add quick-start setup, architecture, and verification documentation.")

        severity_order = {GapSeverity.CRITICAL: 0, GapSeverity.HIGH: 1, GapSeverity.MEDIUM: 2, GapSeverity.LOW: 3}
        gaps.sort(key=lambda g: severity_order[g.severity])

        return {
            "workspace": str(ws),
            "total_gaps": len(gaps),
            "critical_count": sum(1 for g in gaps if g.severity == GapSeverity.CRITICAL),
            "high_count": sum(1 for g in gaps if g.severity == GapSeverity.HIGH),
            "gaps": [g.to_dict() for g in gaps],
            "reverse_engineering_summary": rev_summary,
        }
