"""Branch Management: list, create, switch, inspect, compare, and approval-gated delete."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.openclone.git_agent.runner import GitRunner


class BranchManager:
    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner

    def list_branches(self) -> Dict[str, Any]:
        res = self.runner.run(["branch", "--format=%(refname:short)|%(HEAD)|%(upstream:short)"])
        branches: List[Dict[str, Any]] = []
        current = ""
        for line in res.stdout.splitlines():
            parts = line.split("|")
            if not parts:
                continue
            name = parts[0]
            is_cur = len(parts) > 1 and parts[1] == "*"
            upstream = parts[2] if len(parts) > 2 else ""
            if is_cur:
                current = name
            branches.append({"name": name, "current": is_cur, "upstream": upstream})
        return {"current": current, "branches": branches}

    def create_branch(self, name: str, switch: bool = True) -> Dict[str, Any]:
        args = ["checkout", "-b", name] if switch else ["branch", name]
        res = self.runner.run(args)
        return {"ok": res.ok, "branch": name, "switched": switch and res.ok, "output": res.stdout or res.stderr}

    def switch_branch(self, name: str) -> Dict[str, Any]:
        res = self.runner.run(["checkout", name])
        return {"ok": res.ok, "branch": name, "output": res.stdout or res.stderr}

    def inspect_branch(self, name: Optional[str] = None) -> Dict[str, Any]:
        target = name or "HEAD"
        log_res = self.runner.run(["log", target, "-n5", "--oneline"])
        return {"branch": target, "ok": log_res.ok, "recent_commits": log_res.stdout.splitlines()}

    def has_unmerged_work(self, name: str, base: str = "HEAD") -> bool:
        res = self.runner.run(["branch", "--no-merged", base, "--list", name])
        return bool(res.stdout.strip())

    def delete_branch(self, name: str, *, approved: bool = False, force: bool = False) -> Dict[str, Any]:
        if not approved:
            return {
                "ok": False,
                "blocked": True,
                "reason": "APPROVAL REQUIRED: Destructive branch deletion requires explicit approval (approved=True).",
            }
        unmerged = self.has_unmerged_work(name)
        if unmerged and not force:
            return {
                "ok": False,
                "blocked": True,
                "unmerged": True,
                "reason": f"Branch '{name}' contains unmerged work. Pass force=True with approval to delete.",
            }
        flag = "-D" if force else "-d"
        res = self.runner.run(["branch", flag, name])
        return {"ok": res.ok, "deleted": res.ok, "branch": name, "output": res.stdout or res.stderr}
