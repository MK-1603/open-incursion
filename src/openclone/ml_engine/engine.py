"""OpenClone Machine Learning Engine covering full 15-capability ML lifecycle."""
from __future__ import annotations

import math
import statistics
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from src.openclone.ml_engine.adapters import MLFrameworkAdapter, PythonLinearAdapter, probe_available_frameworks


@dataclass
class MLModelArtifact:
    model_id: str
    name: str
    version: str
    adapter: str
    model_state: Dict[str, Any]
    metrics: Dict[str, float]
    hyperparams: Dict[str, Any] = field(default_factory=dict)
    deployed: bool = False
    created_at: float = field(default_factory=time.time)


class MLEngine:
    """Modular ML lifecycle engine with pluggable framework adapters."""

    def __init__(self, adapter: Optional[MLFrameworkAdapter] = None) -> None:
        self.adapter = adapter or PythonLinearAdapter()
        self.experiments: List[Dict[str, Any]] = []
        self.models: Dict[str, MLModelArtifact] = {}

    def available_frameworks(self) -> Dict[str, bool]:
        return probe_available_frameworks()

    def ingest_dataset(self, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not rows:
            raise ValueError("Dataset cannot be empty.")
        return [dict(r) for r in rows]

    def validate_dataset(self, rows: List[Dict[str, Any]], required_columns: List[str]) -> Dict[str, Any]:
        missing_cols = [c for c in required_columns if any(c not in r for r in rows)]
        null_counts = {c: sum(1 for r in rows if r.get(c) is None) for c in required_columns}
        valid = len(missing_cols) == 0 and all(v == 0 for v in null_counts.values())
        return {"valid": valid, "row_count": len(rows), "missing_columns": missing_cols, "null_counts": null_counts}

    def preprocess_and_engineer_features(
        self,
        rows: List[Dict[str, Any]],
        feature_cols: List[str],
        target_col: str,
    ) -> Tuple[List[List[float]], List[float], Dict[str, Tuple[float, float]]]:
        stats: Dict[str, Tuple[float, float]] = {}
        for col in feature_cols:
            vals = [float(r[col]) for r in rows]
            mean = statistics.mean(vals)
            std = statistics.pstdev(vals) or 1.0
            stats[col] = (mean, std)

        X = [[(float(r[c]) - stats[c][0]) / stats[c][1] for c in feature_cols] for r in rows]
        y = [float(r[target_col]) for r in rows]
        return X, y, stats

    def select_algorithm(self, n_samples: int, task_type: str = "regression") -> str:
        if task_type == "regression":
            return self.adapter.name
        return "threshold-classifier"

    def train_and_evaluate(
        self,
        name: str,
        X: List[List[float]],
        y: List[float],
        version: str = "1.0.0",
        **hyperparams: Any,
    ) -> MLModelArtifact:
        state = self.adapter.train(X, y, **hyperparams)
        preds = self.adapter.predict(state, X)
        metrics = self.evaluate(y, preds)
        artifact = MLModelArtifact(
            model_id=f"mdl-{uuid.uuid4().hex[:8]}",
            name=name,
            version=version,
            adapter=self.adapter.name,
            model_state=state,
            metrics=metrics,
            hyperparams=dict(hyperparams),
        )
        self.models[f"{name}:{version}"] = artifact
        self.experiments.append({
            "experiment_id": f"exp-{uuid.uuid4().hex[:8]}",
            "model_name": name,
            "version": version,
            "hyperparams": dict(hyperparams),
            "metrics": metrics,
            "timestamp": time.time(),
        })
        return artifact

    def evaluate(self, y_true: List[float], y_pred: List[float]) -> Dict[str, float]:
        n = len(y_true)
        mse = sum((a - b) ** 2 for a, b in zip(y_true, y_pred)) / max(1, n)
        rmse = math.sqrt(mse)
        mean_y = sum(y_true) / max(1, n)
        ss_tot = sum((a - mean_y) ** 2 for a in y_true)
        ss_res = sum((a - b) ** 2 for a, b in zip(y_true, y_pred))
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 1.0
        return {"mse": round(mse, 6), "rmse": round(rmse, 6), "r2": round(r2, 6)}

    def optimize_hyperparameters(
        self,
        name: str,
        X: List[List[float]],
        y: List[float],
        learning_rates: Optional[List[float]] = None,
        epochs_list: Optional[List[int]] = None,
    ) -> MLModelArtifact:
        lrs = learning_rates or [0.01, 0.05, 0.1]
        eps = epochs_list or [100, 250]
        best_artifact: Optional[MLModelArtifact] = None
        for lr in lrs:
            for ep in eps:
                cand = self.train_and_evaluate(name, X, y, version="tuned", learning_rate=lr, epochs=ep)
                if best_artifact is None or cand.metrics["rmse"] < best_artifact.metrics["rmse"]:
                    best_artifact = cand
        assert best_artifact is not None
        return best_artifact

    def deploy_model(self, name: str, version: str) -> MLModelArtifact:
        key = f"{name}:{version}"
        if key not in self.models:
            raise KeyError(f"Model '{key}' is not registered.")
        self.models[key].deployed = True
        return self.models[key]

    def detect_drift(self, baseline: List[float], current: List[float], threshold: float = 0.25) -> Dict[str, Any]:
        b_mean = statistics.mean(baseline)
        c_mean = statistics.mean(current)
        b_std = statistics.pstdev(baseline) or 1.0
        z_shift = abs(c_mean - b_mean) / b_std
        return {"drift_detected": z_shift > threshold, "z_shift": round(z_shift, 4), "threshold": threshold}

    def retrain_if_drifted(
        self,
        name: str,
        baseline: List[float],
        current: List[float],
        X_new: List[List[float]],
        y_new: List[float],
        new_version: str = "1.1.0",
    ) -> Dict[str, Any]:
        drift = self.detect_drift(baseline, current)
        if not drift["drift_detected"]:
            return {"retrained": False, "drift": drift}
        artifact = self.train_and_evaluate(name, X_new, y_new, version=new_version)
        return {"retrained": True, "drift": drift, "model_id": artifact.model_id, "version": new_version}
