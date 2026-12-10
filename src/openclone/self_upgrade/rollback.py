"""Upgrade Rollback: preserves backups, records failures, and restores pre-upgrade state."""
from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


class UpgradeRollback:
    """Manages atomic snapshots and deterministic rollback for failed self-upgrades."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()
        self.snapshot_dir = self.workspace_root / ".openclone" / "upgrade_snapshots"

    def create_snapshot(self, plan_id: str, rel_paths: List[str]) -> Dict[str, Optional[str]]:
        snap_root = self.snapshot_dir / f"{plan_id}_{uuid.uuid4().hex[:8]}"
        snap_root.mkdir(parents=True, exist_ok=True)
        backups: Dict[str, Optional[str]] = {}
        for rel in rel_paths:
            target = (self.workspace_root / rel).resolve()
            if self.workspace_root not in target.parents and target != self.workspace_root:
                raise PermissionError(f"Snapshot path escapes workspace: {rel}")
            if target.exists():
                bak = snap_root / f"bak_{uuid.uuid4().hex[:8]}"
                shutil.copy2(target, bak)
                backups[rel] = str(bak)
            else:
                backups[rel] = None
        return backups

    def restore(self, backups: Dict[str, Optional[str]], reason: str = "Upgrade validation failed") -> Dict[str, Any]:
        restored: List[str] = []
        removed: List[str] = []
        for rel, bak in backups.items():
            target = (self.workspace_root / rel).resolve()
            if self.workspace_root not in target.parents:
                continue
            if bak is None:
                if target.exists():
                    target.unlink()
                    removed.append(rel)
            else:
                bak_path = Path(bak)
                if bak_path.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(bak_path, target)
                    restored.append(rel)

        report_path = self.snapshot_dir / f"failure_{int(time.time())}_{uuid.uuid4().hex[:8]}.json"
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        report = {
            "status": "ROLLED_BACK",
            "reason": reason,
            "restored": restored,
            "removed": removed,
            "timestamp": time.time(),
        }
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report
