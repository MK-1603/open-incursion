"""Release Manager: version inspection, release notes generation, and approval-gated tagging."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

from src.openclone.git_agent.models import ValidationProfile
from src.openclone.git_agent.repository import RepositoryIntelligence
from src.openclone.git_agent.runner import GitRunner
from src.openclone.git_agent.validator import PreCommitValidationEngine


class ReleaseManager:
    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner

    def inspect_release(self) -> Dict[str, Any]:
        version_file = self.runner.repo_path / "VERSION"
        version = version_file.read_text(encoding="utf-8").strip() if version_file.exists() else "0.1.0"
        tags_res = self.runner.run(["tag", "--sort=-creatordate"])
        tags = [t for t in tags_res.stdout.splitlines() if t.strip()][:10]
        overview = RepositoryIntelligence(self.runner).inspect(commit_limit=10)
        return {
            "version": version,
            "branch": overview.branch,
            "working_tree_state": overview.working_tree_state,
            "recent_tags": tags,
            "recent_commits": overview.recent_commits,
        }

    def generate_notes(self, limit: int = 15) -> str:
        overview = RepositoryIntelligence(self.runner).inspect(commit_limit=limit)
        lines = [f"# Release Notes ({self.inspect_release()['version']})", ""]
        for c in overview.recent_commits:
            lines.append(f"- `{c['hash'][:7]}` {c['subject']} ({c['author']})")
        return "\n".join(lines)

    def prepare_release(self) -> Dict[str, Any]:
        info = self.inspect_release()
        val = PreCommitValidationEngine(self.runner).validate(ValidationProfile.RELEASE)
        return {
            "release": info,
            "validation": val,
            "ready": val["passed"] and info["working_tree_state"] == "CLEAN",
        }

    def create_tag(self, tag_name: str, message: str = "", *, approved: bool = False) -> Dict[str, Any]:
        if not approved:
            return {
                "ok": False,
                "blocked": True,
                "reason": "APPROVAL REQUIRED: Tag creation requires explicit authorization (approved=True).",
            }
        args = ["tag", "-a", tag_name, "-m", message or f"Release {tag_name}"]
        res = self.runner.run(args)
        return {"ok": res.ok, "tag": tag_name, "output": res.stdout or res.stderr}
