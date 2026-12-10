"""Harness execution environment checkpointing, recovery, and file rollback."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.core.errors import ErrorCode, OpenCloneHarnessError
from src.openclone.loop.repair_executor import RepairExecutor


class ExecutionEnvironment:
    """Provides persistent checkpoints, crash recovery, and atomic rollback inside workspace."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()
        self.checkpoint_dir = self.workspace_root / ".openclone" / "harness_checkpoints"
        self.repair_executor = RepairExecutor(self.workspace_root)

    def save_checkpoint(
        self,
        execution_id: str,
        stage: str,
        state: Dict[str, Any],
        backup_map: Optional[Dict[str, Optional[str]]] = None,
    ) -> Path:
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        cp = self.checkpoint_dir / f"{execution_id}.json"
        payload = {
            "execution_id": execution_id,
            "stage": stage,
            "updated_at": time.time(),
            "state": state,
            "backup_map": backup_map or {},
        }
        cp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        return cp

    def recover_checkpoint(self, execution_id: str) -> Dict[str, Any]:
        cp = self.checkpoint_dir / f"{execution_id}.json"
        if not cp.exists():
            raise OpenCloneHarnessError(
                f"Harness checkpoint '{execution_id}' not found.",
                code=ErrorCode.ERR_HARNESS_RECOVERY.value,
            )
        return json.loads(cp.read_text(encoding="utf-8"))

    def rollback_checkpoint(self, execution_id: str) -> List[str]:
        data = self.recover_checkpoint(execution_id)
        backup_map = data.get("backup_map", {})
        return self.repair_executor.rollback(backup_map)
