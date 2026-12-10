"""Upgrade Planner: converts UpgradeOpportunity items into structured, reversible UpgradePlans."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from src.openclone.self_upgrade.discovery import UpgradeOpportunity


@dataclass
class UpgradePlan:
    plan_id: str
    opportunity_id: str
    problem_description: str
    current_implementation: str
    proposed_implementation: str
    affected_components: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    breaking_change_risk: str = "LOW"
    priority: str = "P2"
    implementation_steps: List[str] = field(default_factory=list)
    testing_requirements: List[str] = field(default_factory=list)
    rollback_strategy: str = "Restore pre-upgrade file backups via UpgradeRollback."

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "opportunity_id": self.opportunity_id,
            "problem_description": self.problem_description,
            "current_implementation": self.current_implementation,
            "proposed_implementation": self.proposed_implementation,
            "affected_components": list(self.affected_components),
            "dependencies": list(self.dependencies),
            "breaking_change_risk": self.breaking_change_risk,
            "priority": self.priority,
            "implementation_steps": list(self.implementation_steps),
            "testing_requirements": list(self.testing_requirements),
            "rollback_strategy": self.rollback_strategy,
        }


class UpgradePlanner:
    """Generates structured UpgradePlan objects from discovered UpgradeOpportunity items."""

    def build_plan(self, opportunity: UpgradeOpportunity) -> UpgradePlan:
        return UpgradePlan(
            plan_id=f"PLAN-{opportunity.opportunity_id}",
            opportunity_id=opportunity.opportunity_id,
            problem_description=opportunity.description,
            current_implementation=f"Detected in: {', '.join(opportunity.affected_files) or 'workspace'}",
            proposed_implementation=f"Apply targeted upgrade for '{opportunity.title}' with full verification.",
            affected_components=list(opportunity.affected_files),
            dependencies=[],
            breaking_change_risk="HIGH" if opportunity.category in ("security_risk", "architecture") else "LOW",
            priority=opportunity.priority,
            implementation_steps=[
                "Snapshot affected files via UpgradeRollback",
                "Apply scoped patches in isolated staging",
                "Run UpgradeValidator (unit, integration, security checks)",
                "Commit upgrade to VersionManager history or rollback on failure",
            ],
            testing_requirements=["pytest tests/", "tools/validate_repository.py"],
        )
