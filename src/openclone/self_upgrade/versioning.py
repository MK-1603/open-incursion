"""Version Manager: tracks framework, module, agent, and plugin versions and upgrade history."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List


class VersionManager:
    """Persists component versions, compatibility metadata, and upgrade history."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()
        self.history_path = self.workspace_root / ".openclone" / "upgrade_history.json"

    def get_framework_version(self) -> str:
        vf = self.workspace_root / "VERSION"
        if vf.is_file():
            return vf.read_text(encoding="utf-8").strip()
        return "2.0.0"

    def record_upgrade(
        self,
        plan_id: str,
        status: str,
        modified_files: List[str],
        details: str = "",
    ) -> Dict[str, Any]:
        history = self.get_history()
        entry = {
            "plan_id": plan_id,
            "framework_version": self.get_framework_version(),
            "status": status,
            "modified_files": list(modified_files),
            "details": details,
            "timestamp": time.time(),
        }
        history.append(entry)
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        self.history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")
        return entry

    def get_history(self) -> List[Dict[str, Any]]:
        if not self.history_path.is_file():
            return []
        try:
            data = json.loads(self.history_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []
