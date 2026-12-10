"""Change Intelligence: diff analysis, categorization, sensitive & large change detection."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from src.openclone.git_agent.runner import GitRunner


SENSITIVE_PATTERNS = (".env", "id_rsa", "id_ed25519", ".pem", ".key", "secrets", "credentials")
SAFE_ENV_TEMPLATES = (".env.example", ".env.template", ".env.sample")


class ChangeIntelligence:
    def __init__(self, runner: GitRunner) -> None:
        self.runner = runner

    def analyze(self, staged_only: bool = False) -> Dict[str, Any]:
        args = ["diff", "--name-status"]
        if staged_only:
            args.insert(1, "--cached")
        ns_res = self.runner.run(args)

        added: List[str] = []
        modified: List[str] = []
        deleted: List[str] = []
        renamed: List[Dict[str, str]] = []

        for line in ns_res.stdout.splitlines():
            parts = line.split("\t")
            if not parts:
                continue
            code = parts[0]
            if code.startswith("R") and len(parts) >= 3:
                renamed.append({"from": parts[1], "to": parts[2]})
            elif code == "A" and len(parts) >= 2:
                added.append(parts[1])
            elif code == "D" and len(parts) >= 2:
                deleted.append(parts[1])
            elif len(parts) >= 2:
                modified.append(parts[1])

        all_files = added + modified + deleted + [r["to"] for r in renamed]
        sensitive_files = [
            f for f in all_files
            if Path(f).name.lower() not in SAFE_ENV_TEMPLATES
            and any(pat in Path(f).name.lower() for pat in SENSITIVE_PATTERNS)
        ]

        diff_args = ["diff", "--stat"]
        if staged_only:
            diff_args.insert(1, "--cached")
        stat_res = self.runner.run(diff_args)

        categories = self._categorize(all_files)
        return {
            "staged_only": staged_only,
            "added": added,
            "modified": modified,
            "deleted": deleted,
            "renamed": renamed,
            "total_changed": len(all_files),
            "categories": categories,
            "primary_category": categories[0] if categories else "chore",
            "sensitive_files": sensitive_files,
            "large_change": len(all_files) >= 15,
            "diff_stat": stat_res.stdout,
        }

    @staticmethod
    def _categorize(files: List[str]) -> List[str]:
        cats: List[str] = []
        lower_files = [f.lower() for f in files]
        if any("test" in f for f in lower_files):
            cats.append("testing")
        if any(f.endswith(".md") or "docs/" in f for f in lower_files):
            cats.append("documentation")
        if any(any(k in f for k in ("security", "auth", "secret")) for f in lower_files):
            cats.append("security")
        if any(any(k in f for k in (".json", ".toml", ".yaml", ".yml", "config")) for f in lower_files):
            cats.append("configuration")
        if any(any(k in f for k in ("src/", "apps/", ".py", ".ts", ".js")) for f in lower_files):
            cats.append("feature")
        return cats or ["chore"]
