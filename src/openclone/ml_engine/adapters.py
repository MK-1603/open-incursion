"""Modular ML framework adapters and availability probes."""
from __future__ import annotations

import importlib.util
from abc import ABC, abstractmethod
from typing import Any, Dict, List


OPTIONAL_ML_FRAMEWORKS = (
    "numpy",
    "pandas",
    "sklearn",
    "torch",
    "tensorflow",
    "xgboost",
    "mlflow",
    "optuna",
)


def probe_available_frameworks() -> Dict[str, bool]:
    """Truthfully report which optional ML frameworks are installed in the Python environment."""
    return {name: (importlib.util.find_spec(name) is not None) for name in OPTIONAL_ML_FRAMEWORKS}


class MLFrameworkAdapter(ABC):
    """Pluggable adapter contract for ML training and inference backends."""

    name: str = "base"

    @abstractmethod
    def train(self, X: List[List[float]], y: List[float], **hyperparams: Any) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def predict(self, model_state: Dict[str, Any], X: List[List[float]]) -> List[float]:
        raise NotImplementedError


class PythonLinearAdapter(MLFrameworkAdapter):
    """Zero-dependency pure-Python gradient-descent linear regression adapter."""

    name = "python-linear-gd"

    def train(self, X: List[List[float]], y: List[float], **hyperparams: Any) -> Dict[str, Any]:
        if not X or len(X) != len(y):
            raise ValueError("Training features X and targets y must be non-empty and equal length.")
        n_samples = len(X)
        n_features = len(X[0])
        lr = float(hyperparams.get("learning_rate", 0.01))
        epochs = int(hyperparams.get("epochs", 200))

        weights = [0.0] * n_features
        bias = 0.0
        for _ in range(epochs):
            grad_w = [0.0] * n_features
            grad_b = 0.0
            for row, target in zip(X, y):
                pred = sum(w * x for w, x in zip(weights, row)) + bias
                err = pred - target
                for j in range(n_features):
                    grad_w[j] += err * row[j]
                grad_b += err
            for j in range(n_features):
                weights[j] -= (lr / n_samples) * grad_w[j]
            bias -= (lr / n_samples) * grad_b

        return {"adapter": self.name, "weights": weights, "bias": bias, "epochs": epochs, "learning_rate": lr}

    def predict(self, model_state: Dict[str, Any], X: List[List[float]]) -> List[float]:
        weights = model_state["weights"]
        bias = float(model_state["bias"])
        return [sum(w * x for w, x in zip(weights, row)) + bias for row in X]
