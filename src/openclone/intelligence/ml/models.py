"""Data models for OpenClone Machine Learning Intelligence Module."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class MLCategory(str, Enum):
    REGRESSION_AND_CLASSIFICATION = "regression_and_classification"
    ENSEMBLE_LEARNING = "ensemble_learning"
    CLUSTERING_AND_DIMENSIONALITY = "clustering_and_dimensionality"
    DEEP_LEARNING = "deep_learning"


class MLTaskType(str, Enum):
    REGRESSION = "regression"
    BINARY_CLASSIFICATION = "binary_classification"
    MULTICLASS_CLASSIFICATION = "multiclass_classification"
    CLUSTERING = "clustering"
    DIMENSIONALITY_REDUCTION = "dimensionality_reduction"
    DENSITY_ESTIMATION = "density_estimation"
    COMPUTER_VISION = "computer_vision"
    NATURAL_LANGUAGE_PROCESSING = "nlp"
    TIME_SERIES = "time_series"
    GRAPH_ANALYSIS = "graph_analysis"
    REPRESENTATION_LEARNING = "representation_learning"


class InterpretabilityLevel(str, Enum):
    HIGH = "high"  # Direct human-interpretable weights/rules (Linear, Decision Tree)
    MEDIUM = "medium"  # Feature importance / surrogate trees (Random Forest, XGBoost)
    LOW = "low"  # Black box / latent representations (Deep Neural Nets)


@dataclass
class ComplexitySpec:
    training_time: str
    inference_time: str
    space_complexity: str


@dataclass
class MLAlgorithmSpecification:
    """Complete specification of a machine learning or deep learning algorithm."""
    algorithm_id: str
    name: str
    category: MLCategory
    supported_tasks: List[MLTaskType]
    definition: str
    mathematical_foundation: str
    working_principle: str
    input_requirements: str
    output_format: str
    use_cases: List[str]
    advantages: List[str]
    limitations: List[str]
    complexity: ComplexitySpec
    preprocessing_requirements: List[str]
    training_procedure: str
    evaluation_metrics: List[str]
    python_implementation_code: str
    example_dataset: str
    practical_project: str
    comparison_with_alternatives: str
    interpretability: InterpretabilityLevel = InterpretabilityLevel.MEDIUM
    optimal_dataset_min_samples: int = 100
    optimal_dataset_max_samples: Optional[int] = None
    max_recommended_dimensions: Optional[int] = None
    optional_libraries: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "algorithm_id": self.algorithm_id,
            "name": self.name,
            "category": self.category.value,
            "supported_tasks": [t.value for t in self.supported_tasks],
            "definition": self.definition,
            "mathematical_foundation": self.mathematical_foundation,
            "working_principle": self.working_principle,
            "input_requirements": self.input_requirements,
            "output_format": self.output_format,
            "use_cases": self.use_cases,
            "advantages": self.advantages,
            "limitations": self.limitations,
            "complexity": {
                "training_time": self.complexity.training_time,
                "inference_time": self.complexity.inference_time,
                "space_complexity": self.complexity.space_complexity,
            },
            "preprocessing_requirements": self.preprocessing_requirements,
            "training_procedure": self.training_procedure,
            "evaluation_metrics": self.evaluation_metrics,
            "example_dataset": self.example_dataset,
            "practical_project": self.practical_project,
            "comparison_with_alternatives": self.comparison_with_alternatives,
            "interpretability": self.interpretability.value,
            "optional_libraries": self.optional_libraries,
        }


@dataclass
class ModelRecommendationRequest:
    task_type: MLTaskType
    dataset_sample_count: int
    feature_dimension_count: int
    data_distribution: str = "tabular_dense"  # tabular_dense, tabular_sparse, image_spatial, sequential_text, graph
    interpretability_priority: InterpretabilityLevel = InterpretabilityLevel.MEDIUM
    max_training_time_budget_sec: float = 3600.0
    latency_constraint_ms: float = 50.0
    accuracy_criticality: float = 0.8  # [0.0 - 1.0]


@dataclass
class ModelCandidateScore:
    algorithm_id: str
    name: str
    fit_score: float  # [0.0 - 1.0]
    category: MLCategory
    rationale: str
    preprocessing_steps: List[str]
    tradeoffs: List[str]
