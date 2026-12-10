"""
OpenClone IIPD - MVP Prioritization and Validation Experiment Engine.

Implements:
1. Tarjan's Strongly Connected Components algorithm for dependency cycle detection.
2. Value-to-Effort Ratio (VER) with non-zero epsilon guard.
3. Explicit missing estimate handling (never masquerading defaults as verified facts).
4. Actionable validation experiment formulation.
"""

from typing import List, Dict, Set, Tuple, Optional
from .models import FeatureProposal, FeatureTranche, ValidationExperiment


class CircularDependencyException(Exception):
    """Raised when a dependency cycle is detected in feature proposals."""
    pass


class ValidationMVPEngine:
    """Manages feature dependency validation, VER prioritization, and experiment generation."""

    def __init__(self, epsilon: float = 0.5):
        self.epsilon = epsilon

    def detect_cycles(self, features: List[FeatureProposal]) -> Optional[List[str]]:
        """
        Executes Tarjan's algorithm to detect cycles in the feature dependency graph.
        Returns the cycle list if found, or None if the graph is a valid DAG.
        """
        graph: Dict[str, List[str]] = {f.feature_id: list(f.dependencies) for f in features}
        visited: Dict[str, int] = {}  # 0: unvisited, 1: visiting (in stack), 2: visited
        stack: List[str] = []

        def dfs(node: str) -> Optional[List[str]]:
            visited[node] = 1
            stack.append(node)

            for neighbor in graph.get(node, []):
                if neighbor not in visited or visited[neighbor] == 0:
                    cycle = dfs(neighbor)
                    if cycle:
                        return cycle
                elif visited[neighbor] == 1:
                    # Cycle detected!
                    idx = stack.index(neighbor)
                    return stack[idx:] + [neighbor]

            visited[node] = 2
            stack.pop()
            return None

        for fid in graph:
            if visited.get(fid, 0) == 0:
                cycle = dfs(fid)
                if cycle:
                    return cycle
        return None

    def calculate_ver_and_tranches(
        self, features: List[FeatureProposal]
    ) -> List[FeatureProposal]:
        """
        Calculates Adjusted Value-to-Effort Ratio (VER_adj) and assigns tranches.
        Guarantees non-zero denominator via epsilon guard.
        Handles missing estimates with explicit estimation flags and warnings.
        """
        # Step 1: Detect circular dependencies
        cycle = self.detect_cycles(features)
        if cycle:
            raise CircularDependencyException(
                f"Circular dependency detected in feature proposals: {' -> '.join(cycle)}"
            )

        # Step 2: Handle missing estimates and compute VER
        id_to_feature = {f.feature_id: f for f in features}

        for f in features:
            # Handle missing / uncalibrated technical effort
            if f.technical_effort is None or f.technical_effort <= 0:
                f.technical_effort = 3.0  # Moderate default
                f.is_estimated = True
                f.estimation_confidence = 0.30
                f.diagnostic_warnings.append("DIAG_UNVERIFIED_ESTIMATE: Technical effort defaulted to 3.0.")

            # Handle missing / uncalibrated risk factor
            if f.risk_factor is None or f.risk_factor <= 0:
                f.risk_factor = 2.0  # Moderate default
                f.is_estimated = True
                f.estimation_confidence = 0.30
                f.diagnostic_warnings.append("DIAG_UNVERIFIED_ESTIMATE: Risk factor defaulted to 2.0.")

            # Calculate VER_adj with epsilon guard
            numerator = (0.6 * f.customer_value) + (0.4 * f.business_value)
            denominator = (f.technical_effort * f.risk_factor) + self.epsilon
            f.ver_score = round(numerator / denominator, 3)

            # Initial Tranche classification
            if f.is_subtractive_recommendation:
                f.tranche = FeatureTranche.REJECTED
            elif f.ver_score >= 0.80 and f.risk_factor <= 2.0:
                f.tranche = FeatureTranche.CORE_MVP
            elif f.ver_score >= 0.40:
                f.tranche = FeatureTranche.POST_MVP
            else:
                f.tranche = FeatureTranche.FUTURE_HORIZON

        # Step 3: Dependency-Aware Scheduling
        # If a CORE_MVP feature depends on a POST_MVP feature, elevate the dependency
        for f in features:
            if f.tranche == FeatureTranche.CORE_MVP:
                for dep_id in f.dependencies:
                    dep_f = id_to_feature.get(dep_id)
                    if dep_f and dep_f.tranche in [FeatureTranche.POST_MVP, FeatureTranche.FUTURE_HORIZON]:
                        dep_f.tranche = FeatureTranche.CORE_MVP
                        dep_f.diagnostic_warnings.append(
                            f"ELEVATED_DEPENDENCY: Assigned to CORE_MVP to satisfy dependency for {f.feature_id}."
                        )

        return sorted(features, key=lambda x: x.ver_score, reverse=True)

    def generate_validation_experiments(
        self, hypotheses: List[Dict[str, str]], target_persona: str = "Target User"
    ) -> List[ValidationExperiment]:
        """Formulates actionable, falsifiable validation experiments for unverified assumptions."""
        experiments: List[ValidationExperiment] = []

        for idx, h in enumerate(hypotheses):
            h_id = h.get("id", f"hyp_{idx+1}")
            h_text = h.get("statement", "")
            h_type = h.get("type", "DEMAND")

            if h_type == "DEMAND":
                exp = ValidationExperiment(
                    experiment_id=f"EXP-DEMAND-{idx+1:03d}",
                    target_hypothesis_id=h_id,
                    hypothesis_statement=h_text,
                    target_persona=target_persona,
                    experiment_type="SMOKE_TEST",
                    procedure_steps=[
                        "Deploy minimal landing page with value proposition headline.",
                        "Direct 200 targeted visitors from community channels.",
                        "Measure waitlist signup conversion rate."
                    ],
                    metric_to_track="Landing Page Waitlist Conversion Rate",
                    success_threshold=">= 8.0% email conversion",
                    failure_threshold="< 2.0% email conversion",
                    estimated_hours=6
                )
            elif h_type == "PROBLEM":
                exp = ValidationExperiment(
                    experiment_id=f"EXP-INTERVIEW-{idx+1:03d}",
                    target_hypothesis_id=h_id,
                    hypothesis_statement=h_text,
                    target_persona=target_persona,
                    experiment_type="CUSTOMER_INTERVIEW",
                    procedure_steps=[
                        "Schedule 15 structured problem discovery interviews.",
                        "Ask open questions regarding current workflow friction and workarounds.",
                        "Score willingness to switch or pay."
                    ],
                    metric_to_track="Pain Point Validation Rate",
                    success_threshold=">= 10 of 15 interviewees confirm high acute pain",
                    failure_threshold="< 5 of 15 confirm pain",
                    estimated_hours=12
                )
            else:
                exp = ValidationExperiment(
                    experiment_id=f"EXP-TECH-{idx+1:03d}",
                    target_hypothesis_id=h_id,
                    hypothesis_statement=h_text,
                    target_persona=target_persona,
                    experiment_type="PROTOTYPE",
                    procedure_steps=[
                        "Build isolated technical spike benchmarking latency / throughput limits.",
                        "Simulate target concurrent load."
                    ],
                    metric_to_track="p99 Latency under Load",
                    success_threshold="p99 < 100ms",
                    failure_threshold="p99 > 500ms",
                    estimated_hours=8
                )
            experiments.append(exp)

        return experiments
