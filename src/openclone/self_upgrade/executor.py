"""Upgrade Executor: applies scoped, AST-validated upgrade patches in isolated staging."""
from __future__ import annotations

import ast
import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from src.openclone.self_upgrade.approval import UpgradeApprovalGate
from src.openclone.self_upgrade.planner import UpgradePlan
from src.openclone.self_upgrade.rollback import UpgradeRollback


@dataclass
class UpgradePatch:
    target_path: str
    new_content: str
    description: str = "Scoped self-upgrade patch"


@dataclass
class UpgradeExecutionResult:
    applied: bool
    status: str  # APPLIED, BLOCKED, ROLLED_BACK, FAILED
    reason: str
    modified_files: List[str] = field(default_factory=list)
    backups: Dict[str, Optional[str]] = field(default_factory=dict)


class UpgradeExecutor:
    """Applies approved upgrade patches atomically with workspace confinement and rollback."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()
        self.approval_gate = UpgradeApprovalGate()
        self.rollback = UpgradeRollback(self.workspace_root)

    def apply(
        self,
        plan: UpgradePlan,
        patches: List[UpgradePatch],
        approved: bool = False,
        critical_approved: bool = False,
    ) -> UpgradeExecutionResult:
        if not patches:
            return UpgradeExecutionResult(applied=False, status="FAILED", reason="No patches provided.")

        target_paths = [p.target_path for p in patches]
        auth = self.approval_gate.check(plan, target_paths, approved=approved, critical_approved=critical_approved)
        if not auth["authorized"]:
            return UpgradeExecutionResult(applied=False, status="BLOCKED", reason=str(auth["reason"]))

        # Validate confinement & Python AST before mutating any file
        resolved_targets: List[tuple[Path, UpgradePatch]] = []
        for patch in patches:
            if not patch.target_path or patch.target_path.strip() in (".", "./"):
                return UpgradeExecutionResult(applied=False, status="BLOCKED", reason="Invalid target_path.")
            target = (self.workspace_root / patch.target_path).resolve()
            if self.workspace_root not in target.parents:
                return UpgradeExecutionResult(applied=False, status="BLOCKED", reason=f"Path escapes workspace: {patch.target_path}")
            if target.suffix == ".py":
                try:
                    ast.parse(patch.new_content, filename=str(target))
                except SyntaxError as exc:
                    return UpgradeExecutionResult(applied=False, status="FAILED", reason=f"AST syntax error in {patch.target_path}: {exc}")
            resolved_targets.append((target, patch))

        backups = self.rollback.create_snapshot(plan.plan_id, target_paths)
        staging = self.workspace_root / ".openclone" / "upgrade_staging"
        staging.mkdir(parents=True, exist_ok=True)
        modified: List[str] = []

        try:
            for target, patch in resolved_targets:
                tmp = staging / f"upg_{uuid.uuid4().hex[:8]}"
                tmp.write_text(patch.new_content, encoding="utf-8")
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(tmp, target)
                modified.append(patch.target_path)
            return UpgradeExecutionResult(
                applied=True,
                status="APPLIED",
                reason=f"Applied {len(modified)} upgrade patch(es).",
                modified_files=modified,
                backups=backups,
            )
        except Exception as exc:
            self.rollback.restore(backups, reason=f"Apply exception: {exc}")
            return UpgradeExecutionResult(
                applied=False,
                status="ROLLED_BACK",
                reason=f"Execution error rolled back: {exc}",
                backups=backups,
            )
