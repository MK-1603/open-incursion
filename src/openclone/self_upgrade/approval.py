"""Upgrade Approval Gate: enforces human sign-off for upgrades and critical runtime protection."""
from __future__ import annotations

import posixpath
from typing import Dict, List

from src.openclone.self_upgrade.planner import UpgradePlan


class UpgradeApprovalGate:
    """Blocks unapproved upgrades, especially to critical runtime, permission, or recovery modules."""

    CRITICAL_RUNTIME_PATHS = (
        "src/openclone/self_upgrade",
        "src/openclone/harness/security.py",
        "src/openclone/harness/policy.py",
        "src/openclone/harness/sandbox.py",
        "src/openclone/harness/engine.py",
        "src/openclone/workforce/agent_runtime.py",
        "src/openclone/loop/repair_executor.py",
        "src/openclone/runtime/workforce.py",
        "security/",
        "pyproject.toml",
        ".env",
    )

    def requires_separate_critical_approval(self, target_paths: List[str]) -> bool:
        for raw in target_paths:
            norm = posixpath.normpath(raw.replace("\\", "/")).lstrip("./").lower()
            if any(crit in norm for crit in self.CRITICAL_RUNTIME_PATHS):
                return True
        return False

    def check(
        self,
        plan: UpgradePlan,
        target_paths: List[str],
        approved: bool = False,
        critical_approved: bool = False,
    ) -> Dict[str, object]:
        if self.requires_separate_critical_approval(target_paths) and not critical_approved:
            return {
                "authorized": False,
                "requires_critical_approval": True,
                "reason": "Upgrade modifies critical runtime, permission, or recovery modules and requires separate critical approval.",
            }
        if not approved:
            return {
                "authorized": False,
                "requires_critical_approval": False,
                "reason": f"Upgrade plan '{plan.plan_id}' requires explicit human approval before execution.",
            }
        return {"authorized": True, "requires_critical_approval": False, "reason": "Upgrade approved."}
