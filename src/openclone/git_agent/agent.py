"""Unified GitAgent orchestrator integrating all Git Agent subsystems."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.git_agent.branches import BranchManager
from src.openclone.git_agent.changes import ChangeIntelligence
from src.openclone.git_agent.commits import CommitManager
from src.openclone.git_agent.conflicts import ConflictAssistant
from src.openclone.git_agent.models import ValidationProfile
from src.openclone.git_agent.release import ReleaseManager
from src.openclone.git_agent.remotes import PushPullManager
from src.openclone.git_agent.repository import RepositoryIntelligence
from src.openclone.git_agent.reviewer import CodeReviewEngine
from src.openclone.git_agent.runner import GitRunner
from src.openclone.git_agent.validator import PreCommitValidationEngine


class GitAgent:
    """OpenClone Git Agent: intelligent version control & engineering automation."""

    AGENT_ID = "git-agent"

    def __init__(self, repo_path: Optional[Path] = None) -> None:
        self.repo_path = (repo_path or Path.cwd()).resolve()
        self.runner = GitRunner(self.repo_path)
        self.repository = RepositoryIntelligence(self.runner)
        self.changes = ChangeIntelligence(self.runner)
        self.branches = BranchManager(self.runner)
        self.reviewer = CodeReviewEngine(self.runner)
        self.validator = PreCommitValidationEngine(self.runner)
        self.commits = CommitManager(self.runner)
        self.remotes = PushPullManager(self.runner)
        self.conflicts = ConflictAssistant(self.runner)
        self.release = ReleaseManager(self.runner)
        self.audit_log: List[Dict[str, Any]] = []

    def status_overview(self) -> Dict[str, Any]:
        overview = self.repository.inspect()
        change_info = self.changes.analyze(staged_only=False) if overview.is_repo else {}
        return {"overview": overview.to_dict(), "changes": change_info}

    def run_git_workflow(
        self,
        *,
        profile: ValidationProfile = ValidationProfile.STANDARD,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        overview = self.repository.inspect()
        if not overview.is_repo:
            return {"ok": False, "error": "Not a Git repository."}
        changes = self.changes.analyze(staged_only=False)
        review = self.reviewer.review(staged_only=False)
        validation = self.validator.validate(profile=profile, staged_only=False)
        suggestion = self.commits.suggest_message(staged_only=bool(overview.staged_files))
        record = {
            "dry_run": dry_run,
            "overview": overview.to_dict(),
            "changes": changes,
            "review": review,
            "validation": validation,
            "commit_suggestion": suggestion,
            "ready_for_approval": review["passed"] and validation["passed"],
        }
        self.audit_log.append({"action": "run_git_workflow", "ready": record["ready_for_approval"]})
        return record
