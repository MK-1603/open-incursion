"""Humanizer Documentation Intelligence Engine for OpenClone.

Refines technical documentation into clear, natural, cadence-balanced professional prose,
eliminating robotic patterns, repetitive buzzwords, and AI cliches.
Repository: https://github.com/blader/humanizer
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import re


@dataclass
class HumanizerProseScorecard:
    """Readability and natural prose scorecard."""
    raw_character_count: int
    raw_word_count: int
    cadence_score: float  # [0.0 - 1.0] (sentence length variance)
    cliche_penalty: float  # [0.0 - 1.0]
    final_readability_grade: str  # A, B, C
    flagged_robotic_phrases: List[str]
    suggested_improvements: List[str]


class HumanizerDocumentationEngine:
    """Transforms robotic, repetitive tech prose into natural, compelling developer documentation."""

    ROBOTIC_AI_PATTERNS = [
        (r"\bdelve into\b", "explore / examine"),
        (r"\bit is crucial to remember that\b", "remember that"),
        (r"\bin today's fast-paced digital world\b", "today"),
        (r"\btapestry of\b", "combination of / network of"),
        (r"\btestament to\b", "evidence of"),
        (r"\bleveraging\b", "using"),
        (r"\bseamlessly integrates\b", "integrates"),
        (r"\bparadigm shift\b", "shift / change"),
        (r"\bfoster collaboration\b", "collaborate"),
        (r"\bharnessing the power of\b", "using"),
    ]

    def audit_prose(self, text: str) -> HumanizerProseScorecard:
        """Analyze text for sentence length variance and overused AI buzzwords."""
        words = text.split()
        word_count = len(words)
        char_count = len(text)

        # Sentence length variance (cadence)
        sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
        sentence_lengths = [len(s.split()) for s in sentences]

        if len(sentence_lengths) > 1:
            avg_len = sum(sentence_lengths) / len(sentence_lengths)
            variance = sum((x - avg_len) ** 2 for x in sentence_lengths) / len(sentence_lengths)
            std_dev = variance ** 0.5
            # Good cadence has varied sentence lengths (std_dev between 5 and 15 words)
            cadence = min(1.0, std_dev / 10.0)
        else:
            cadence = 0.5

        flagged = []
        improvements = []
        for pat, replacement in self.ROBOTIC_AI_PATTERNS:
            matches = re.findall(pat, text, re.IGNORECASE)
            if matches:
                flagged.append(matches[0])
                improvements.append(f"Replace '{matches[0]}' with '{replacement}'")

        cliche_penalty = min(0.6, len(flagged) * 0.1)
        score = max(0.0, min(1.0, (cadence * 0.6 + 0.4) - cliche_penalty))

        if score >= 0.85:
            grade = "A"
        elif score >= 0.70:
            grade = "B"
        else:
            grade = "C"

        return HumanizerProseScorecard(
            raw_character_count=char_count,
            raw_word_count=word_count,
            cadence_score=round(cadence, 2),
            cliche_penalty=round(cliche_penalty, 2),
            final_readability_grade=grade,
            flagged_robotic_phrases=flagged,
            suggested_improvements=improvements,
        )

    def humanize_text(self, text: str) -> str:
        """Perform automatic substitution of common robotic cliches with direct prose."""
        polished = text
        for pat, replacement in self.ROBOTIC_AI_PATTERNS:
            polished = re.sub(pat, replacement, polished, flags=re.IGNORECASE)
        return polished
