"""Repository Intelligence: inspects real Git repo state, branches, remotes, and history."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from src.openclone.git_agent.models import GitRepoOverview
from src.openclone.git_agent.runner import GitRunner


class RepositoryIntelligence:
    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner

    def inspect(self, commit_limit: int = 10) -> GitRepoOverview:
        top = self.runner.run(["rev-parse", "--show-toplevel"])
        if not top.ok or not top.stdout:
            return GitRepoOverview(
                is_repo=False,
                repo_name=self.runner.repo_path.name,
                repo_root=str(self.runner.repo_path),
                branch="",
                working_tree_state="NOT_A_GIT_REPO",
            )

        repo_root = Path(top.stdout.strip())
        branch_res = self.runner.run(["symbolic-ref", "--short", "HEAD"])
        detached = not branch_res.ok
        branch = branch_res.stdout.strip() if branch_res.ok else "HEAD (detached)"

        remotes_res = self.runner.run(["remote", "-v"])
        remotes_map: Dict[str, str] = {}
        for line in remotes_res.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0] not in remotes_map:
                remotes_map[parts[0]] = parts[1]
        remotes = [{"name": k, "url": v} for k, v in remotes_map.items()]

        status_res = self.runner.run(["status", "--porcelain=v1"])
        staged: List[str] = []
        unstaged: List[str] = []
        untracked: List[str] = []
        conflicted: List[str] = []
        for line in status_res.stdout.splitlines():
            if len(line) < 4:
                continue
            x, y, path_str = line[0], line[1], line[3:]
            if "U" in (x, y) or (x == "A" and y == "A") or (x == "D" and y == "D"):
                conflicted.append(path_str)
            elif x == "?" and y == "?":
                untracked.append(path_str)
            else:
                if x not in (" ", "?"):
                    staged.append(path_str)
                if y not in (" ", "?"):
                    unstaged.append(path_str)

        git_dir_res = self.runner.run(["rev-parse", "--git-dir"])
        git_dir = Path(git_dir_res.stdout.strip()) if git_dir_res.ok else repo_root / ".git"
        if not git_dir.is_absolute():
            git_dir = repo_root / git_dir
        merge_in_progress = (git_dir / "MERGE_HEAD").exists()
        rebase_in_progress = (git_dir / "rebase-merge").exists() or (git_dir / "rebase-apply").exists()

        if conflicted or merge_in_progress or rebase_in_progress:
            wt_state = "CONFLICT" if conflicted else "MERGE_OR_REBASE"
        elif staged or unstaged or untracked:
            wt_state = "MODIFIED"
        else:
            wt_state = "CLEAN"

        log_res = self.runner.run(["log", f"-n{commit_limit}", "--pretty=format:%H|%an|%ae|%ad|%s", "--date=short"])
        commits: List[Dict[str, str]] = []
        authors_set = set()
        if log_res.ok and log_res.stdout:
            for line in log_res.stdout.splitlines():
                parts = line.split("|", 4)
                if len(parts) == 5:
                    commits.append(
                        {
                            "hash": parts[0],
                            "author": parts[1],
                            "email": parts[2],
                            "date": parts[3],
                            "subject": parts[4],
                        }
                    )
                    authors_set.add(parts[1])

        return GitRepoOverview(
            is_repo=True,
            repo_name=repo_root.name,
            repo_root=str(repo_root),
            branch=branch,
            remotes=remotes,
            working_tree_state=wt_state,
            staged_files=staged,
            unstaged_files=unstaged,
            untracked_files=untracked,
            conflicted_files=conflicted,
            merge_in_progress=merge_in_progress,
            rebase_in_progress=rebase_in_progress,
            detached_head=detached,
            recent_commits=commits,
            authors=sorted(authors_set),
        )
