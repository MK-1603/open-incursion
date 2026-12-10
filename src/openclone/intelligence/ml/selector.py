"""Model Selection Engine for OpenClone Machine Learning Intelligence."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from openclone.intelligence.ml.models import (
    InterpretabilityLevel,
    MLAlgorithmSpecification,
    MLCategory,
    MLTaskType,
    ModelCandidateScore,
    ModelRecommendationRequest,
)
from openclone.intelligence.ml.inventory import get_all_algorithms


class ModelSelectionEngine:
    """Intelligent recommendation engine matching engineering requirements to optimal ML algorithms."""

    def __init__(self):
        self.inventory: Dict[str, MLAlgorithmSpecification] = get_all_algorithms()

    def recommend_model(self, req: ModelRecommendationRequest) -> List[ModelCandidateScore]:
        """Score and rank all 20 algorithms based on task, dataset size, dimensions, interpretability, and latency."""
        candidates: List[ModelCandidateScore] = []

        for algo_id, algo in self.inventory.items():
            # Filter 1: Must support target task
            if req.task_type not in algo.supported_tasks:
                continue

            score = 0.50
            rationales = []
            tradeoffs = []

            # Factor 1: Data distribution fit
            if req.data_distribution == "image_spatial":
                if algo_id in ("cnn", "transformers"):
                    score += 0.35
                    rationales.append("Top-tier spatial feature extraction architecture")
                else:
                    score -= 0.30
                    tradeoffs.append("Non-spatial architecture requires vectorization flattening")
            elif req.data_distribution == "sequential_text":
                if algo_id in ("transformers", "rnn", "naive_bayes"):
                    score += 0.35
                    rationales.append("Natural architecture for sequential/lexical token representations")
                else:
                    score -= 0.25
            elif req.data_distribution == "graph":
                if algo_id == "gnn":
                    score += 0.40
                    rationales.append("Native relational graph message-passing architecture")
                else:
                    score -= 0.30
            elif req.data_distribution in ("tabular_dense", "tabular_sparse"):
                if algo_id in ("xgboost", "random_forest", "gradient_boosting", "logistic_regression", "linear_regression"):
                    score += 0.30
                    rationales.append("Premier performance benchmark on tabular feature matrices")

            # Factor 2: Dataset sample size
            if req.dataset_sample_count < 1000:
                if algo.category == MLCategory.DEEP_LEARNING:
                    score -= 0.30
                    tradeoffs.append("Deep models heavily prone to overfitting on small sample sizes (< 1,000)")
                elif algo.category in (MLCategory.REGRESSION_AND_CLASSIFICATION, MLCategory.ENSEMBLE_LEARNING):
                    score += 0.15
                    rationales.append("Strong generalization on small sample regimes")
            elif req.dataset_sample_count > 100_000:
                if algo_id == "k_nearest_neighbors":
                    score -= 0.40
                    tradeoffs.append("Inference time scales linearly with N: prohibitive on 100k+ samples")
                elif algo_id in ("xgboost", "mlp", "transformers"):
                    score += 0.15
                    rationales.append("Scales efficiently to massive sample volumes")

            # Factor 3: Interpretability Priority
            if req.interpretability_priority == InterpretabilityLevel.HIGH:
                if algo.interpretability == InterpretabilityLevel.HIGH:
                    score += 0.25
                    rationales.append("100% human-interpretable weights/rules for regulatory compliance")
                elif algo.interpretability == InterpretabilityLevel.LOW:
                    score -= 0.35
                    tradeoffs.append("Black-box latent representations violate high-interpretability mandate")

            # Factor 4: Latency constraint (e.g. < 10ms microservice response)
            if req.latency_constraint_ms < 10.0:
                if algo_id in ("linear_regression", "logistic_regression", "naive_bayes", "decision_tree"):
                    score += 0.20
                    rationales.append("Microsecond O(p) inference latency")
                elif algo_id in ("transformers", "random_forest"):
                    score -= 0.20
                    tradeoffs.append("High inference FLOP budget may challenge sub-10ms requirement")

            final_score = max(0.05, min(0.99, score))
            candidates.append(ModelCandidateScore(
                algorithm_id=algo.algorithm_id,
                name=algo.name,
                fit_score=round(final_score, 3),
                category=algo.category,
                rationale="; ".join(rationales) if rationales else "Compatible baseline architecture",
                preprocessing_steps=algo.preprocessing_requirements,
                tradeoffs=tradeoffs,
            ))

        candidates.sort(key=lambda c: c.fit_score, reverse=True)
        return candidates
