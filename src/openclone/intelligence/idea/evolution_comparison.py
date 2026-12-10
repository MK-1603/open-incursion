"""
OpenClone IIPD - Idea Evolution, Versioning, and Multi-Idea Comparison Engine.

Tracks state transitions across idea versions, compares competing opportunities,
and analyzes assumption validation diffs.
"""

from typing import List, Dict, Optional, Any
from datetime import datetime
from .models import RefinedProductIdea, IdeaScorecard


class EvolutionComparisonEngine:
    """Manages idea versioning, assumption resolution diffs, and tradeoff comparisons."""

    def __init__(self):
        self.version_history: Dict[str, List[RefinedProductIdea]] = {}

    def record_version(self, idea: RefinedProductIdea) -> None:
        """Stores a snapshot of the idea version."""
        if idea.idea_id not in self.version_history:
            self.version_history[idea.idea_id] = []
        self.version_history[idea.idea_id].append(idea)

    def compute_version_diff(self, idea_id: str, v_from: int, v_to: int) -> Dict[str, Any]:
        """Calculates difference in scores, features, and assumptions between versions."""
        history = self.version_history.get(idea_id, [])
        from_idea = next((i for i in history if i.version == v_from), None)
        to_idea = next((i for i in history if i.version == v_to), None)

        if not from_idea or not to_idea:
            return {"error": f"Versions {v_from} or {v_to} not found for idea {idea_id}."}

        score_diff = {
            "opportunity_score_change": (
                (to_idea.scorecard.opportunity_score or 0.0) - (from_idea.scorecard.opportunity_score or 0.0)
            ),
            "evidence_confidence_change": round(
                to_idea.scorecard.evidence_confidence - from_idea.scorecard.evidence_confidence, 3
            ),
            "execution_readiness_change": round(
                to_idea.scorecard.execution_readiness - from_idea.scorecard.execution_readiness, 2
            ),
        }

        from_assumptions = {a.assumption_id: a.validation_status for a in from_idea.assumptions}
        to_assumptions = {a.assumption_id: a.validation_status for a in to_idea.assumptions}
        resolved = [aid for aid, st in to_assumptions.items() if st == "VALIDATED" and from_assumptions.get(aid) != "VALIDATED"]

        return {
            "idea_id": idea_id,
            "from_version": v_from,
            "to_version": v_to,
            "score_diff": score_diff,
            "resolved_assumptions": resolved,
            "feature_count_change": len(to_idea.features) - len(from_idea.features),
        }

    def compare_ideas(self, ideas: List[RefinedProductIdea]) -> Dict[str, Any]:
        """Compares up to 5 competing concepts side-by-side across standardized axes."""
        comparison_matrix: List[Dict[str, Any]] = []

        for idea in ideas[:5]:
            comparison_matrix.append({
                "idea_id": idea.idea_id,
                "title": idea.refined_title,
                "primary_category": idea.primary_category,
                "opportunity_score": idea.scorecard.opportunity_score,
                "evaluation_coverage": f"{idea.scorecard.evaluation_coverage * 100:.1f}%",
                "evidence_confidence": idea.scorecard.evidence_confidence,
                "execution_readiness": idea.scorecard.execution_readiness,
                "philosophy_alignment": idea.scorecard.philosophy_alignment,
                "core_mvp_feature_count": len([f for f in idea.features if f.tranche.value == "CORE_MVP"]),
                "critical_blockers_count": len(idea.scorecard.critical_blockers),
            })

        # Rank by opportunity score
        ranked = sorted(
            comparison_matrix,
            key=lambda x: (x["opportunity_score"] or 0.0) * x["evidence_confidence"],
            reverse=True
        )

        return {
            "comparison_matrix": comparison_matrix,
            "recommended_opportunity": ranked[0]["idea_id"] if ranked else None,
            "rationale": "Ranked by Expected Value (Opportunity Index × Evidence Confidence)."
        }
