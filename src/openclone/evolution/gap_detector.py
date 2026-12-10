"""Capability Gap Detection Engine (Phase 8)."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import json
from typing import Any, Dict, List
import uuid

from src.openclone.evolution.store import EvolutionStore
from src.openclone.system_intel.engine import SystemIntelligenceEngine


@dataclass
class GapProposal:
    gap_id: str
    problem_description: str
    existing_implementation: str
    proposed_solution: str
    expected_benefits: str
    affected_modules: List[str]
    dependencies: List[str]
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    compatibility_impact: str
    complexity: str  # LOW, MEDIUM, HIGH
    testing_requirements: str
    rollback_strategy: str
    priority_score: float
    status: str = "OPEN"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class CapabilityGapDetector:
    """Compares live SystemIntelligenceEngine state against verified discoveries."""

    def __init__(self, store: EvolutionStore, system_intel: SystemIntelligenceEngine):
        self.store = store
        self.system_intel = system_intel

    def detect_gaps(self) -> List[GapProposal]:
        health = self.system_intel.generate_health_report()
        known_modules = {m.lower() for m in health.modules}
        known_mcp = {m.lower() for m in self.system_intel.get_capability_inventory()["mcp_tools"]}
        known_providers = {p["name"].lower() for p in health.ai_providers}

        with self.store.connect() as conn:
            discoveries = conn.execute(
                "SELECT * FROM discoveries WHERE status IN ('VERIFIED', 'STAGED', 'APPROVED')"
            ).fetchall()
            existing_problems = {
                r["problem_description"]
                for r in conn.execute("SELECT problem_description FROM capability_gaps").fetchall()
            }

        proposals: List[GapProposal] = []
        now = datetime.now(timezone.utc).isoformat()

        for disc in discoveries:
            name_lower = disc["name"].lower()
            token = name_lower.replace(" ", "_").replace("-", "_")
            is_covered = (
                token in known_modules
                or name_lower in known_providers
                or any(name_lower in m for m in known_mcp)
            )
            if is_covered:
                continue

            problem = f"Missing or unintegrated capability: {disc['name']} ({disc['version']})"
            if problem in existing_problems:
                continue

            risk = "HIGH" if disc["category"] == "security" else "MEDIUM"
            priority = 95.0 if disc["category"] == "security" else round(float(disc["confidence"]) * 80.0, 2)
            gap = GapProposal(
                gap_id=f"GAP-{uuid.uuid4().hex[:8].upper()}",
                problem_description=problem,
                existing_implementation="Not present in active OpenClone capability registry",
                proposed_solution=f"Evaluate and stage {disc['name']} ({disc['version']}) from {disc['source_url']}",
                expected_benefits=f"Adds verified {disc['category']} capability: {disc['summary'][:120]}",
                affected_modules=["src/openclone/evolution", "src/openclone/intelligence"],
                dependencies=[disc["category"]],
                risk_level=risk,
                compatibility_impact="Additive / backward-compatible if gated via Level 3 approval",
                complexity="MEDIUM",
                testing_requirements="Unit, schema validation, and regression suite pass required",
                rollback_strategy="Revert staging registration or restore git checkpoint",
                priority_score=priority,
            )
            with self.store.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO capability_gaps (
                        gap_id, problem_description, existing_implementation, proposed_solution,
                        expected_benefits, affected_modules, dependencies, risk_level,
                        compatibility_impact, complexity, testing_requirements, rollback_strategy,
                        priority_score, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        gap.gap_id,
                        gap.problem_description,
                        gap.existing_implementation,
                        gap.proposed_solution,
                        gap.expected_benefits,
                        json.dumps(gap.affected_modules),
                        json.dumps(gap.dependencies),
                        gap.risk_level,
                        gap.compatibility_impact,
                        gap.complexity,
                        gap.testing_requirements,
                        gap.rollback_strategy,
                        gap.priority_score,
                        gap.status,
                        now,
                    ),
                )
            self.store.emit_event("GAP_DETECTED", "CapabilityGapDetector", gap.to_dict())
            proposals.append(gap)

        # Also surface architectural missing capabilities reported by SystemIntelligenceEngine
        for missing_item in health.missing_capabilities:
            problem = f"System intelligence missing capability: {missing_item}"
            if problem in existing_problems:
                continue
            gap = GapProposal(
                gap_id=f"GAP-{uuid.uuid4().hex[:8].upper()}",
                problem_description=problem,
                existing_implementation="Missing module",
                proposed_solution=f"Implement {missing_item}",
                expected_benefits="Resolves structural capability gap",
                affected_modules=["src/openclone"],
                dependencies=[],
                risk_level="MEDIUM",
                compatibility_impact="Additive",
                complexity="MEDIUM",
                testing_requirements="Full regression + acceptance tests",
                rollback_strategy="Git revert",
                priority_score=85.0,
            )
            proposals.append(gap)

        return proposals

    def list_gaps(self) -> List[Dict[str, Any]]:
        with self.store.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM capability_gaps ORDER BY priority_score DESC, created_at DESC"
            ).fetchall()
        return [
            {
                **dict(r),
                "affected_modules": json.loads(r["affected_modules"]),
                "dependencies": json.loads(r["dependencies"]),
            }
            for r in rows
        ]
