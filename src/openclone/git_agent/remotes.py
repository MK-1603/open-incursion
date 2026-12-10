"""Push, Pull, Fetch, Sync, and Remote Inspection with strict approval and force-push guards."""
from __future__ import annotations

from typing import Any, Dict, Optional

from src.openclone.git_agent.repository import RepositoryIntelligence
from src.openclone.git_agent.runner import GitRunner


class PushPullManager:
    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner

    def list_remotes(self) -> Dict[str, Any]:
        res = self.runner.run(["remote", "-v"])
        remotes = {}
        for line in res.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0] not in remotes:
                remotes[parts[0]] = parts[1]
        return {"remotes": [{"name": k, "url": v} for k, v in remotes.items()]}

    def prepare_push(self, remote: str = "origin", branch: Optional[str] = None) -> Dict[str, Any]:
        overview = RepositoryIntelligence(self.runner).inspect()
        target_branch = branch or overview.branch
        ahead_behind = self.runner.run(["rev-list", "--left-right", "--count", f"{remote}/{target_branch}...HEAD"])
        behind, ahead = 0, 0
        if ahead_behind.ok and ahead_behind.stdout:
            parts = ahead_behind.stdout.split()
            if len(parts) == 2:
                behind, ahead = int(parts[0]), int(parts[1])
        return {
            "remote": remote,
            "branch": target_branch,
            "uncommitted_changes": overview.working_tree_state != "CLEAN",
            "ahead": ahead,
            "behind": behind,
            "diverged": ahead > 0 and behind > 0,
        }

    def push(self, remote: str = "origin", branch: Optional[str] = None, *, approved: bool = False, force: bool = False) -> Dict[str, Any]:
        if not approved:
            return {
                "ok": False,
                "blocked": True,
                "reason": "APPROVAL REQUIRED: git push requires explicit user authorization (approved=True).",
            }
        plan = self.prepare_push(remote=remote, branch=branch)
        if force:
            return {
                "ok": False,
                "blocked": True,
                "reason": "Force push is disabled by default to protect remote history.",
                "plan": plan,
            }
        args = ["push", "-u", remote, plan["branch"]]
        res = self.runner.run(args)
        return {"ok": res.ok, "plan": plan, "output": res.stdout or res.stderr}

    def fetch(self, remote: str = "origin") -> Dict[str, Any]:
        res = self.runner.run(["fetch", remote])
        return {"ok": res.ok, "remote": remote, "output": res.stdout or res.stderr}

    def pull(self, remote: str = "origin", branch: Optional[str] = None) -> Dict[str, Any]:
        overview = RepositoryIntelligence(self.runner).inspect()
        if overview.working_tree_state != "CLEAN":
            return {
                "ok": False,
                "blocked": True,
                "reason": "Uncommitted changes detected in working tree. Commit or stash before pulling.",
            }
        target_branch = branch or overview.branch
        res = self.runner.run(["pull", remote, target_branch])
        return {"ok": res.ok, "remote": remote, "branch": target_branch, "output": res.stdout or res.stderr}
