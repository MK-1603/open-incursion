"""Platform Operations Service Layer.

Replaces user-facing CLI commands with clean, API-ready service methods
for diagnostics, runtime inspection, configuration, and repository status.
"""
from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

from src.open_incursion.engine.master import MasterEngine


class PlatformOpsService:
    """Unified service layer exposing migrated CLI business logic to the Platform API."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root.resolve()
        self.engine = MasterEngine(self.workspace_root)

    def system_health(self) -> Dict[str, Any]:
        """Replaces CLI `doctor` and `runtime` commands."""
        return {
            "status": "healthy",
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "git_available": shutil.which("git") is not None,
            "node_available": shutil.which("node") is not None,
            "workspace_root": str(self.workspace_root),
        }

    def repository_status(self) -> Dict[str, Any]:
        """Read-only repository inspection replacing CLI git status wrappers."""
        try:
            branch = subprocess.check_output(
                ["git", "-C", str(self.workspace_root), "branch", "--show-current"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
        except Exception:
            branch = "unknown"
        return {
            "workspace": str(self.workspace_root),
            "branch": branch or "unborn",
            "read_only_default": True,
        }

    def overview(self) -> Dict[str, Any]:
        """Aggregate platform overview for the browser dashboard."""
        reg = self.engine.registry.summary()
        mcp_servers = self.engine.mcp.list_servers()
        return {
            "platform": "Open Incursion",
            "tagline": "One Core. Every Engineering Workflow.",
            "health": self.system_health(),
            "repository": self.repository_status(),
            "urls": self.engine.urls.to_dict(),
            "agents_count": reg["agent_count"],
            "skills_count": reg["skill_count"],
            "mcp_servers_count": len(mcp_servers),
            "memory_records_count": len(self.engine.memory.list_records(limit=500)),
            "workflows_count": len(self.engine.workflows.list_workflows()),
            "execution_history": self.engine.workflows.history()[:10],
        }
