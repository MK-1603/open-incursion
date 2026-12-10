"""Unified Self-Upgrade Engine coordinating Discovery, Planning, Approval, Execution, Validation, and Rollback."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.self_upgrade.discovery import UpgradeDiscovery, UpgradeOpportunity
from src.openclone.self_upgrade.executor import UpgradeExecutor, UpgradePatch
from src.openclone.self_upgrade.planner import UpgradePlan, UpgradePlanner
from src.openclone.self_upgrade.rollback import UpgradeRollback
from src.openclone.self_upgrade.validator import UpgradeValidator
from src.openclone.self_upgrade.versioning import VersionManager


class SelfUpgradeEngine:
    """End-to-end governed self-upgrade orchestrator for OpenClone."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        self.discovery = UpgradeDiscovery(self.workspace_root)
        self.planner = UpgradePlanner()
        self.executor = UpgradeExecutor(self.workspace_root)
        self.validator = UpgradeValidator(self.workspace_root)
        self.rollback = UpgradeRollback(self.workspace_root)
        self.versioning = VersionManager(self.workspace_root)

    def discover_opportunities(self) -> List[UpgradeOpportunity]:
        return self.discovery.scan()

    def plan_upgrade(self, opportunity: UpgradeOpportunity) -> UpgradePlan:
        return self.planner.build_plan(opportunity)

    def plan_department_upgrade(self, department_id: str, registry: Any) -> UpgradePlan:
        """Build an UpgradePlan aware of inter-department dependencies."""
        deps = registry.resolve_dependencies(department_id)
        opp = UpgradeOpportunity(
            opportunity_id=f"UPG-DEPT-{department_id}",
            category="department_upgrade",
            title=f"Upgrade department '{department_id}'",
            description=f"Governed upgrade for {department_id} with dependencies {deps}",
            affected_files=[],
            priority="P2",
        )
        plan = self.planner.build_plan(opp)
        plan.dependencies = list(deps)
        return plan

    def execute_and_validate(
        self,
        plan: UpgradePlan,
        patches: List[UpgradePatch],
        approved: bool = False,
        critical_approved: bool = False,
        validation_commands: Optional[List[List[str]]] = None,
    ) -> Dict[str, Any]:
        exec_res = self.executor.apply(
            plan=plan,
            patches=patches,
            approved=approved,
            critical_approved=critical_approved,
        )
        if not exec_res.applied:
            self.versioning.record_upgrade(plan.plan_id, exec_res.status, [], exec_res.reason)
            return {
                "status": exec_res.status,
                "reason": exec_res.reason,
                "modified_files": [],
                "validation": None,
            }

        val_res = self.validator.validate(commands=validation_commands)
        if not val_res.passed:
            rb = self.rollback.restore(exec_res.backups, reason=val_res.summary)
            self.versioning.record_upgrade(plan.plan_id, "ROLLED_BACK", exec_res.modified_files, val_res.summary)
            return {
                "status": "ROLLED_BACK",
                "reason": val_res.summary,
                "modified_files": exec_res.modified_files,
                "validation": val_res.checks,
                "rollback": rb,
            }

        self.versioning.record_upgrade(plan.plan_id, "SUCCEEDED", exec_res.modified_files, val_res.summary)
        return {
            "status": "SUCCEEDED",
            "reason": val_res.summary,
            "modified_files": exec_res.modified_files,
            "validation": val_res.checks,
        }
