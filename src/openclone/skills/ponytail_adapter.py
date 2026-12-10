"""Ponytail Code Engineering Adapter for OpenClone.

Enforces laser-focused, minimal code generation avoiding unnecessary files,
bloated abstractions, and speculative over-engineering.
Repository: https://github.com/DietrichGebert/ponytail
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import difflib
import re


@dataclass
class PonytailDiffAudit:
    """Audit report evaluating the discipline and focus of proposed code changes."""
    total_lines_added: int
    total_lines_removed: int
    file_count: int
    unnecessary_abstractions_detected: List[str]
    discipline_score: float  # [0.0 - 1.0]
    approved: bool
    feedback: List[str] = field(default_factory=list)


class PonytailDisciplineEngine:
    """Analyzes diffs to prevent speculative bloat and ensure targeted edits."""

    SPECULATIVE_PATTERNS = [
        (r"class\s+\w+Factory\b", "Unnecessary Factory class for simple instantiation"),
        (r"class\s+\w+Manager\b", "Vague 'Manager' class abstraction"),
        (r"class\s+\w+Helper\b", "Ambiguous 'Helper' class"),
        (r"abstractmethod\b", "Premature abstraction before multiple implementations exist"),
        (r"# TODO:\s*future\b", "Speculative future hooks"),
    ]

    def audit_change(
        self,
        original_content: str,
        modified_content: str,
        filename: str = "",
    ) -> PonytailDiffAudit:
        """Audit a single file change for minimal scope and absence of bloat."""
        orig_lines = original_content.splitlines()
        mod_lines = modified_content.splitlines()

        diff = list(difflib.unified_diff(orig_lines, mod_lines))
        added = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
        removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))

        detected_abstractions = []
        feedback = []

        for pattern, explanation in self.SPECULATIVE_PATTERNS:
            matches = re.findall(pattern, modified_content)
            if matches and not re.findall(pattern, original_content):
                detected_abstractions.append(explanation)
                feedback.append(f"Ponytail Warning: {explanation}")

        # Discipline score calculation
        # Optimal changes are compact and targeted to the problem
        ratio = (added + removed)
        score = 1.0
        if ratio > 500:
            score -= 0.3
            feedback.append("Large diff volume: consider splitting into focused micro-commits.")
        if detected_abstractions:
            score -= len(detected_abstractions) * 0.15

        score = max(0.0, min(1.0, score))
        approved = score >= 0.70 and len(detected_abstractions) == 0

        return PonytailDiffAudit(
            total_lines_added=added,
            total_lines_removed=removed,
            file_count=1,
            unnecessary_abstractions_detected=detected_abstractions,
            discipline_score=score,
            approved=approved,
            feedback=feedback,
        )

    def extract_minimal_patch(self, original: str, modified: str) -> str:
        """Produce a unified patch formatted strictly for minimal application."""
        orig_lines = original.splitlines(keepends=True)
        mod_lines = modified.splitlines(keepends=True)
        return "".join(difflib.unified_diff(orig_lines, mod_lines, fromfile="a", tofile="b"))
