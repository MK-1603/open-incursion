"""Conflict Assistant & Git Error Analyzer."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from src.openclone.git_agent.repository import RepositoryIntelligence
from src.openclone.git_agent.runner import GitRunner


class ConflictAssistant:
    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner

    def inspect_conflicts(self) -> Dict[str, Any]:
        overview = RepositoryIntelligence(self.runner).inspect()
        details: List[Dict[str, Any]] = []
        for rel in overview.conflicted_files:
            fp = self.runner.repo_path / rel
            markers = 0
            if fp.exists():
                try:
                    text = fp.read_text(encoding="utf-8", errors="replace")
                    markers = text.count("<<<<<<<")
                except OSError:
                    markers = 0
            details.append(
                {
                    "file": rel,
                    "conflict_sections": markers,
                    "suggestion": "Inspect <<<<<<< / ======= / >>>>>>> blocks, choose resolution, stage, and run tests.",
                }
            )
        return {
            "has_conflicts": len(details) > 0,
            "merge_in_progress": overview.merge_in_progress,
            "rebase_in_progress": overview.rebase_in_progress,
            "detached_head": overview.detached_head,
            "conflicted_files": details,
        }

    @staticmethod
    def diagnose_git_error(message: str) -> Dict[str, str]:
        low = message.lower()
        if "index.lock" in low or "unable to create" in low and ".lock" in low:
            return {
                "category": "lock_file",
                "diagnosis": "A stale Git lock file is blocking index/ref updates.",
                "remediation": "Verify no other git process is running, then remove the stale .git/index.lock file with confirmation.",
            }
        if "non-fast-forward" in low or "rejected" in low:
            return {
                "category": "non_fast_forward",
                "diagnosis": "Remote branch has commits not present locally.",
                "remediation": "Run `openclone git fetch` and `openclone git pull` (or rebase) before pushing.",
            }
        if "authentication failed" in low or "permission denied" in low:
            return {
                "category": "authentication",
                "diagnosis": "Git remote authentication or permissions failed.",
                "remediation": "Verify SSH keys or credential helper configuration without printing tokens.",
            }
        if "no upstream branch" in low or "has no upstream" in low:
            return {
                "category": "missing_upstream",
                "diagnosis": "Current branch has no configured upstream tracking branch.",
                "remediation": "Push with upstream tracking (`git push -u origin <branch>`).",
            }
        return {
            "category": "general_git_error",
            "diagnosis": "Unclassified Git error.",
            "remediation": "Inspect `openclone git status` and recent git output.",
        }
