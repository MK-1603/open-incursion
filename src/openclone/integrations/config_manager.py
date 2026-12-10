"""Central Integration Configuration Manager for Antigravity, Claude Code, and MCP hosts."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from typing import Any, Dict, List, Optional


class IntegrationConfigManager:
    """Safely discovers, merges, backs up, validates, and removes OpenClone MCP entries."""

    OPENCLONE_KEYS = ("openclone", "openclone-uiux")

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = Path(repo_root).resolve()

    def build_mcp_entries(self, *, python_exe: Optional[str] = None) -> Dict[str, Any]:
        py = python_exe or sys.executable
        return {
            "openclone": {
                "command": py,
                "args": ["-m", "src.openclone.mcp.server"],
                "cwd": str(self.repo_root),
            },
            "openclone-uiux": {
                "command": py,
                "args": [str(self.repo_root / "mcp" / "server.py")],
            },
        }

    def merge_mcp_config(
        self,
        config_path: Path,
        *,
        dry_run: bool = False,
        python_exe: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Safely merge OpenClone MCP servers into config_path without clobbering unrelated servers."""
        target = Path(config_path)
        existing: Dict[str, Any] = {}
        backup_path: Optional[str] = None

        if target.exists():
            raw = target.read_text(encoding="utf-8")
            existing = json.loads(raw) if raw.strip() else {}
            if not dry_run:
                bak = target.with_suffix(target.suffix + ".bak")
                shutil.copy2(target, bak)
                backup_path = str(bak)

        merged = dict(existing)
        servers = dict(merged.get("mcpServers") or {})
        servers.update(self.build_mcp_entries(python_exe=python_exe))
        merged["mcpServers"] = servers

        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8", newline="\n")

        return {
            "config_path": str(target),
            "dry_run": dry_run,
            "backup_path": backup_path,
            "servers": list(servers.keys()),
        }

    def remove_openclone_entries(self, config_path: Path, *, dry_run: bool = False) -> Dict[str, Any]:
        """Remove only OpenClone-owned MCP keys, preserving all unrelated servers."""
        target = Path(config_path)
        if not target.exists():
            return {"config_path": str(target), "removed": [], "preserved": []}
        data = json.loads(target.read_text(encoding="utf-8"))
        servers = dict(data.get("mcpServers") or {})
        removed = [k for k in self.OPENCLONE_KEYS if k in servers]
        for k in removed:
            servers.pop(k, None)
        data["mcpServers"] = servers
        if not dry_run:
            target.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
        return {"config_path": str(target), "removed": removed, "preserved": list(servers.keys())}
