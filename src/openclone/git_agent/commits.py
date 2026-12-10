"""Commit Manager: Conventional Commit suggestion, staged validation, and approval-gated commit."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.openclone.git_agent.changes import ChangeIntelligence
from src.openclone.git_agent.models import ValidationProfile
from src.openclone.git_agent.runner import GitRunner
from src.openclone.git_agent.validator import PreCommitValidationEngine


class CommitManager:
    TYPE_MAP = {
        "feature": "feat",
        "testing": "test",
        "documentation": "docs",
        "security": "security",
        "configuration": "chore",
        "chore": "chore",
    }

    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner

    def suggest_message(self, staged_only: bool = True) -> Dict[str, Any]:
        info = ChangeIntelligence(self.runner).analyze(staged_only=staged_only)
        if info["total_changed"] == 0 and staged_only:
            info = ChangeIntelligence(self.runner).analyze(staged_only=False)
        primary = info["primary_category"]
        ctype = self.TYPE_MAP.get(primary, "chore")
        changed = info["added"] + info["modified"] + info["deleted"]
        scope_hint = changed[0].split("/")[0] if changed else "repo"
        if len(changed) == 1:
            desc = f"update {changed[0]}"
        elif changed:
            desc = f"update {len(changed)} files in {scope_hint}"
        else:
            desc = "update repository state"
        suggestion = f"{ctype}: {desc}"
        return {
            "suggested_message": suggestion,
            "category": primary,
            "changed_files": changed,
        }

    def validate_staged(self) -> Dict[str, Any]:
        status = self.runner.run(["diff", "--cached", "--name-only"])
        staged = [f for f in status.stdout.splitlines() if f.strip()]
        if not staged:
            return {"ready": False, "staged_files": [], "reason": "No staged files. Stage approved files first."}
        val = PreCommitValidationEngine(self.runner).validate(ValidationProfile.QUICK, staged_only=True)
        return {"ready": val["passed"], "staged_files": staged, "validation": val}

    def create_commit(self, message: str, *, approved: bool = False, files_to_stage: Optional[List[str]] = None) -> Dict[str, Any]:
        if not approved:
            return {
                "ok": False,
                "blocked": True,
                "reason": "APPROVAL REQUIRED: Commit creation requires explicit approval (approved=True).",
            }
        if not message or not message.strip():
            return {"ok": False, "reason": "Commit message cannot be empty."}

        if files_to_stage:
            for fp in files_to_stage:
                add_res = self.runner.run(["add", "--", fp])
                if not add_res.ok:
                    return {"ok": False, "reason": f"Failed to stage '{fp}': {add_res.stderr}"}

        staged_check = self.validate_staged()
        if not staged_check["ready"]:
            return {"ok": False, "reason": staged_check.get("reason", "Staged validation failed"), "validation": staged_check}

        commit_res = self.runner.run(["commit", "-m", message.strip()])
        if not commit_res.ok:
            return {"ok": False, "reason": commit_res.stderr or commit_res.stdout}

        head_res = self.runner.run(["log", "-1", "--oneline"])
        return {
            "ok": True,
            "committed": True,
            "commit": head_res.stdout,
            "staged_files": staged_check["staged_files"],
        }

    def history(self, limit: int = 10) -> List[Dict[str, str]]:
        res = self.runner.run(["log", f"-n{limit}", "--pretty=format:%h|%an|%ad|%s", "--date=short"])
        items: List[Dict[str, str]] = []
        for line in res.stdout.splitlines():
            parts = line.split("|", 3)
            if len(parts) == 4:
                items.append({"hash": parts[0], "author": parts[1], "date": parts[2], "subject": parts[3]})
        return items
