"""OpenClone MLOps Engine: experiment tracking, model registry, versioning, serving, monitoring & retraining."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from src.openclone.ml_engine.engine import MLEngine, MLModelArtifact


class ModelRegistry:
    """Versioned registry for trained ML model artifacts and stage transitions."""

    def __init__(self) -> None:
        self._artifacts: Dict[str, MLModelArtifact] = {}
        self._stages: Dict[str, str] = {}  # key -> STAGING | PRODUCTION | ARCHIVED

    def register(self, artifact: MLModelArtifact, stage: str = "STAGING") -> str:
        key = f"{artifact.name}:{artifact.version}"
        self._artifacts[key] = artifact
        self._stages[key] = stage
        return key

    def promote(self, name: str, version: str, stage: str = "PRODUCTION") -> str:
        key = f"{name}:{version}"
        if key not in self._artifacts:
            raise KeyError(f"Model '{key}' not found in registry.")
        self._stages[key] = stage
        self._artifacts[key].deployed = (stage == "PRODUCTION")
        return stage

    def get(self, name: str, version: str) -> Optional[MLModelArtifact]:
        return self._artifacts.get(f"{name}:{version}")

    def list_models(self) -> List[Dict[str, Any]]:
        return [
            {
                "key": k,
                "model_id": a.model_id,
                "adapter": a.adapter,
                "stage": self._stages.get(k, "STAGING"),
                "metrics": a.metrics,
            }
            for k, a in self._artifacts.items()
        ]


class MLOpsEngine:
    """Coordinates training pipelines, model registry, serving, drift monitoring, and retraining."""

    def __init__(self, ml_engine: Optional[MLEngine] = None, registry: Optional[ModelRegistry] = None) -> None:
        self.ml_engine = ml_engine or MLEngine()
        self.registry = registry or ModelRegistry()
        self.monitoring_logs: List[Dict[str, Any]] = []

    def run_training_pipeline(
        self,
        model_name: str,
        X: List[List[float]],
        y: List[float],
        version: str = "1.0.0",
        promote_to_production: bool = True,
        **hyperparams: Any,
    ) -> Dict[str, Any]:
        artifact = self.ml_engine.train_and_evaluate(model_name, X, y, version=version, **hyperparams)
        key = self.registry.register(artifact, stage="STAGING")
        stage = self.registry.promote(model_name, version, "PRODUCTION") if promote_to_production else "STAGING"
        return {
            "model_key": key,
            "model_id": artifact.model_id,
            "stage": stage,
            "metrics": artifact.metrics,
            "reproducibility_manifest": {
                "adapter": artifact.adapter,
                "hyperparams": artifact.hyperparams,
                "sample_count": len(X),
                "timestamp": time.time(),
            },
        }

    def serve_predict(self, model_name: str, version: str, X: List[List[float]]) -> List[float]:
        artifact = self.registry.get(model_name, version)
        if not artifact:
            raise KeyError(f"Model '{model_name}:{version}' not registered.")
        return self.ml_engine.adapter.predict(artifact.model_state, X)

    def monitor_and_retrain(
        self,
        model_name: str,
        baseline: List[float],
        current: List[float],
        X_new: List[List[float]],
        y_new: List[float],
        next_version: str = "1.1.0",
    ) -> Dict[str, Any]:
        res = self.ml_engine.retrain_if_drifted(model_name, baseline, current, X_new, y_new, new_version=next_version)
        self.monitoring_logs.append({"model_name": model_name, **res, "timestamp": time.time()})
        if res.get("retrained"):
            art = self.ml_engine.models[f"{model_name}:{next_version}"]
            self.registry.register(art, stage="STAGING")
        return res
