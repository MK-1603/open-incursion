"""Zero-dependency pure Python reference implementations for key machine learning algorithms."""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple


class PurePythonLinearRegression:
    """1D and multi-dimensional OLS linear regression in pure Python."""

    def __init__(self):
        self.weights: List[float] = []
        self.bias: float = 0.0

    def fit(self, X: List[List[float]], y: List[float], lr: float = 0.01, epochs: int = 500) -> None:
        n_samples = len(X)
        n_features = len(X[0])
        self.weights = [0.0] * n_features
        self.bias = 0.0

        for _ in range(epochs):
            for i in range(n_samples):
                y_pred = sum(w * x for w, x in zip(self.weights, X[i])) + self.bias
                error = y_pred - y[i]
                for j in range(n_features):
                    self.weights[j] -= lr * (2.0 / n_samples) * error * X[i][j]
                self.bias -= lr * (2.0 / n_samples) * error

    def predict(self, X: List[List[float]]) -> List[float]:
        return [sum(w * x for w, x in zip(self.weights, row)) + self.bias for row in X]


class PurePythonLogisticRegression:
    """Binary logistic regression with sigmoid activation in pure Python."""

    def __init__(self):
        self.weights: List[float] = []
        self.bias: float = 0.0

    @staticmethod
    def _sigmoid(z: float) -> float:
        z = max(-50.0, min(50.0, z))
        return 1.0 / (1.0 + math.exp(-z))

    def fit(self, X: List[List[float]], y: List[int], lr: float = 0.05, epochs: int = 300) -> None:
        n_samples = len(X)
        n_features = len(X[0])
        self.weights = [0.0] * n_features
        self.bias = 0.0

        for _ in range(epochs):
            for i in range(n_samples):
                z = sum(w * x for w, x in zip(self.weights, X[i])) + self.bias
                p = self._sigmoid(z)
                err = p - y[i]
                for j in range(n_features):
                    self.weights[j] -= lr * (err * X[i][j])
                self.bias -= lr * err

    def predict_proba(self, X: List[List[float]]) -> List[float]:
        return [self._sigmoid(sum(w * x for w, x in zip(self.weights, row)) + self.bias) for row in X]

    def predict(self, X: List[List[float]], threshold: float = 0.5) -> List[int]:
        return [1 if p >= threshold else 0 for p in self.predict_proba(X)]


class PurePythonKNN:
    """K-Nearest Neighbors classifier in pure Python."""

    def __init__(self, k: int = 3):
        self.k = k
        self.X_train: List[List[float]] = []
        self.y_train: List[int] = []

    def fit(self, X: List[List[float]], y: List[int]) -> None:
        self.X_train = [row[:] for row in X]
        self.y_train = list(y)

    def predict(self, X: List[List[float]]) -> List[int]:
        predictions = []
        for query in X:
            distances = []
            for i, target in enumerate(self.X_train):
                d = math.sqrt(sum((a - b) ** 2 for a, b in zip(query, target)))
                distances.append((d, self.y_train[i]))
            distances.sort(key=lambda pair: pair[0])
            k_labels = [label for _, label in distances[:self.k]]
            most_common = max(set(k_labels), key=k_labels.count)
            predictions.append(most_common)
        return predictions


class PurePythonKMeans:
    """K-Means clustering in pure Python."""

    def __init__(self, k: int = 2, max_iter: int = 50):
        self.k = k
        self.max_iter = max_iter
        self.centroids: List[List[float]] = []

    def fit(self, X: List[List[float]]) -> List[int]:
        n_features = len(X[0])
        # Initialize centroids with first k points
        self.centroids = [X[i][:] for i in range(self.k)]

        labels = [0] * len(X)
        for _ in range(self.max_iter):
            # Assignment step
            for i, point in enumerate(X):
                min_dist = float("inf")
                best_c = 0
                for c_idx, centroid in enumerate(self.centroids):
                    d = sum((a - b) ** 2 for a, b in zip(point, centroid))
                    if d < min_dist:
                        min_dist = d
                        best_c = c_idx
                labels[i] = best_c

            # Update step
            new_centroids = [[0.0] * n_features for _ in range(self.k)]
            counts = [0] * self.k
            for i, point in enumerate(X):
                c = labels[i]
                counts[c] += 1
                for j in range(n_features):
                    new_centroids[c][j] += point[j]

            for c in range(self.k):
                if counts[c] > 0:
                    for j in range(n_features):
                        new_centroids[c][j] /= counts[c]
                else:
                    new_centroids[c] = self.centroids[c][:]

            self.centroids = new_centroids

        return labels
