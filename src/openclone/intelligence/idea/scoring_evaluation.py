"""
OpenClone IIPD - Mathematical Scoring Engine (OIIS).

Implements the decoupled scoring triad:
1. S_opp* (Evaluated Opportunity Index) with explicit Coverage Ratio (Cov)
2. C_evi (Evidence Confidence)
3. R_exec (Execution Readiness bounded exponential decay)
4. A_phil (Strategic Philosophy Alignment ratio)
"""

import math
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timezone
from .models import DimensionEvaluation, IdeaScorecard, ProductPhilosophyProfile


DEFAULT_DIMENSION_WEIGHTS: Dict[str, float] = {
    "problem_significance": 0.25,
    "market_opportunity": 0.20,
    "competitive_moat": 0.20,
    "business_viability": 0.15,
    "technical_feasibility": 0.10,
    "innovation_value": 0.10,
}


class OIISScoringEngine:
    """Calculates mathematical idea evaluations without arbitrary synthetic defaults."""

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or DEFAULT_DIMENSION_WEIGHTS
        # Ensure weight normalization
        total_w = sum(self.weights.values())
        if total_w > 0:
            self.weights = {k: v / total_w for k, v in self.weights.items()}

    def evaluate_opportunity(
        self, evaluations: Dict[str, Optional[float]]
    ) -> Tuple[Optional[float], float, List[str]]:
        """
        Computes Evaluated Opportunity Index (S_opp*) and Evaluation Coverage Ratio (Cov).
        Unassessed dimensions are excluded from the numerator and denominator.
        """
        known_weighted_sum = 0.0
        coverage = 0.0
        unassessed: List[str] = []

        for dim, weight in self.weights.items():
            score = evaluations.get(dim)
            if score is not None:
                clamped_score = max(0.0, min(100.0, score))
                known_weighted_sum += (clamped_score * weight)
                coverage += weight
            else:
                unassessed.append(dim)

        if coverage > 0.0:
            s_opp_star = known_weighted_sum / coverage
            return round(s_opp_star, 2), round(coverage, 4), unassessed
        else:
            return None, 0.0, unassessed

    def calculate_execution_readiness(
        self, u_crit: int, u_maj: int, u_min: int
    ) -> float:
        """
        Computes Execution Readiness (R_exec) in (0.0, 100.0] using strictly decreasing
        exponential decay. Mathematically incapable of returning negative numbers.
        """
        penalty = (0.40 * max(0, u_crit)) + (0.15 * max(0, u_maj)) + (0.05 * max(0, u_min))
        r_exec = 100.0 * math.exp(-penalty)
        return round(max(0.01, min(100.0, r_exec)), 2)

    def evaluate_philosophy_alignment(
        self,
        stated_preferences: Dict[str, str],
        architecture_choices: Dict[str, str]
    ) -> float:
        """
        Evaluates Strategic Philosophy Alignment (A_phil) in [0.0, 1.0].
        Separates user personal taste from inherent product opportunity.
        """
        if not stated_preferences:
            return 1.0  # Neutral alignment when user specifies no specific taste

        compliant_count = 0
        total_count = len(stated_preferences)

        for key, pref_val in stated_preferences.items():
            arch_val = architecture_choices.get(key)
            if arch_val and arch_val.lower() == pref_val.lower():
                compliant_count += 1

        return round(compliant_count / total_count, 2)

    def generate_scorecard(
        self,
        dimension_scores: Dict[str, Optional[float]],
        dimension_rationales: Dict[str, str],
        evidence_confidence: float,
        critical_ambiguities: int,
        major_ambiguities: int,
        minor_ambiguities: int,
        philosophy_alignment: float = 1.0,
        blocking_risks: Optional[List[str]] = None,
    ) -> IdeaScorecard:
        """Assembles the complete, audited IdeaScorecard."""
        s_opp_star, cov, unassessed = self.evaluate_opportunity(dimension_scores)
        r_exec = self.calculate_execution_readiness(
            critical_ambiguities, major_ambiguities, minor_ambiguities
        )

        dim_evals: Dict[str, DimensionEvaluation] = {}
        for dim, weight in self.weights.items():
            dim_evals[dim] = DimensionEvaluation(
                dimension_name=dim,
                score=dimension_scores.get(dim),
                weight=weight,
                rationale=dimension_rationales.get(dim, "Not evaluated.")
            )

        blockers = list(blocking_risks or [])
        if critical_ambiguities > 0:
            blockers.append(f"{critical_ambiguities} unresolved critical ambiguities remain.")

        return IdeaScorecard(
            opportunity_score=s_opp_star,
            evaluation_coverage=cov,
            unassessed_dimensions=unassessed,
            evidence_confidence=round(max(0.0, min(1.0, evidence_confidence)), 3),
            execution_readiness=r_exec,
            philosophy_alignment=round(max(0.0, min(1.0, philosophy_alignment)), 2),
            dimension_evaluations=dim_evals,
            critical_blockers=blockers,
            evaluated_at=datetime.now(timezone.utc).isoformat()
        )
