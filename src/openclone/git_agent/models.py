"""Data models for the OpenClone Git Agent."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class ValidationProfile(str, Enum):
    QUICK = "quick"
    STANDARD = "standard"
    FULL = "full"
    SECURITY = "security"
    RELEASE = "release"


@dataclass
class GitCommandResult:
    args: List[str]
    exit_code: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.exit_code == 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class GitRepoOverview:
    is_repo: bool
    repo_name: str
    repo_root: str
    branch: str
    remotes: List[Dict[str, str]] = field(default_factory=list)
    working_tree_state: str = "CLEAN"
    staged_files: List[str] = field(default_factory=list)
    unstaged_files: List[str] = field(default_factory=list)
    untracked_files: List[str] = field(default_factory=list)
    conflicted_files: List[str] = field(default_factory=list)
    merge_in_progress: bool = False
    rebase_in_progress: bool = False
    detached_head: bool = False
    recent_commits: List[Dict[str, str]] = field(default_factory=list)
    authors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ReviewFinding:
    finding: str
    severity: str
    file: str
    line: Optional[int]
    explanation: str
    suggested_fix: str
    validation_status: str = "verified"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ValidationCheckResult:
    name: str
    status: str  # passed | failed | skipped
    output: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
