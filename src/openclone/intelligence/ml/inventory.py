"""Exhaustive inventory of all 20 canonical machine learning and deep learning algorithms for OpenClone."""
from __future__ import annotations

from typing import Dict, List, Optional
from openclone.intelligence.ml.models import (
    ComplexitySpec,
    InterpretabilityLevel,
    MLAlgorithmSpecification,
    MLCategory,
    MLTaskType,
)


def get_all_algorithms() -> Dict[str, MLAlgorithmSpecification]:
    """Return dictionary of all 20 canonical machine learning specifications."""
    algos: List[MLAlgorithmSpecification] = [
        # ====================================================================
        # A. REGRESSION AND CLASSIFICATION (5 Algorithms)
        # ====================================================================
        MLAlgorithmSpecification(
            algorithm_id="linear_regression",
            name="Linear Regression",
            category=MLCategory.REGRESSION_AND_CLASSIFICATION,
            supported_tasks=[MLTaskType.REGRESSION],
            definition="Supervised linear model modeling relationship between scalar dependent variable y and one or more explanatory variables X via linear combinations.",
            mathematical_foundation="y = X·β + ε; Objective: Minimize MSE = ||y - X·β||_2^2; Closed-form: β* = (X^T·X)^(-1)·X^T·y (OLS) or Gradient Descent.",
            working_principle="Fits a hyperplane minimizing the sum of squared vertical residuals between actual targets and linear projections.",
            input_requirements="Continuous numerical features, centered and normalized; no collinearity (VIF < 5).",
            output_format="Continuous real-valued prediction y ∈ ℝ.",
            use_cases=["Real estate pricing", "Financial risk forecasting", "Demand elasticity estimation", "Scientific trend extrapolation"],
            advantages=["Fastest training and inference", "100% analytically interpretable weights", "Closed-form OLS solution requires zero tuning"],
            limitations=["Fails on non-linear relationships", "Extremely sensitive to outliers", "Prone to multi-collinearity breakdown"],
            complexity=ComplexitySpec(training_time="O(n·p^2 + p^3) OLS or O(epochs·n·p) GD", inference_time="O(p)", space_complexity="O(p)"),
            preprocessing_requirements=["Missing value imputation", "Z-score standardization", "Variance Inflation Factor (VIF) collinearity filter"],
            training_procedure="1. Calculate X^T·X. 2. Invert matrix. 3. Multiply by X^T·y. Or apply mini-batch gradient descent with L2 (Ridge) penalty.",
            evaluation_metrics=["Mean Squared Error (MSE)", "Root Mean Squared Error (RMSE)", "R-squared (R²)", "Mean Absolute Error (MAE)"],
            python_implementation_code="""class LinearRegression:
    def fit(self, X, y):
        # OLS: beta = (X^T X)^-1 X^T y
        X_b = np.c_[np.ones((len(X), 1)), X]
        self.beta = np.linalg.pinv(X_b.T @ X_b) @ X_b.T @ y
    def predict(self, X):
        X_b = np.c_[np.ones((len(X), 1)), X]
        return X_b @ self.beta""",
            example_dataset="California Housing Dataset (20,640 samples, 8 features)",
            practical_project="Automated Cloud Compute Resource Cost Forecaster based on memory and CPU request trends.",
            comparison_with_alternatives="Compared to Random Forest: drastically faster and interpretable, but lacks capacity for complex feature interactions.",
            interpretability=InterpretabilityLevel.HIGH,
            optional_libraries=["scikit-learn", "numpy"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="logistic_regression",
            name="Logistic Regression",
            category=MLCategory.REGRESSION_AND_CLASSIFICATION,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION],
            definition="Supervised classification model estimating probability of categorical target using logistic sigmoid function over linear predictor.",
            mathematical_foundation="P(y=1|x) = σ(z) = 1 / (1 + e^(-(w^T·x + b))); Loss: Binary Cross-Entropy L(w) = -1/N Σ [y·log(p) + (1-y)·log(1-p)].",
            working_principle="Maps linear decision hyperplane through logistic S-curve into bounded probability space [0, 1].",
            input_requirements="Numerical continuous and one-hot categorical features; scaled to zero mean and unit variance.",
            output_format="Calibrated probability score p ∈ [0, 1] and binary class label {0, 1}.",
            use_cases=["Customer churn prediction", "Credit default scoring", "Spam email filtering", "Medical triage risk classification"],
            advantages=["Calibrated probabilistic outputs", "High interpretability via odds ratios: exp(w_i)", "Extremely lightweight inference"],
            limitations=["Linear decision boundary cannot separate XOR-like non-linear manifolds", "Requires L1/L2 regularization on high dimensions"],
            complexity=ComplexitySpec(training_time="O(epochs·n·p) via L-BFGS or SGD", inference_time="O(p)", space_complexity="O(p)"),
            preprocessing_requirements=["Standard scaling", "One-hot encoding", "Outlier clipping"],
            training_procedure="Iterative optimization (L-BFGS, Newton-CG, or Adam) minimizing binary cross-entropy loss with L2 weight decay.",
            evaluation_metrics=["ROC-AUC", "Log-Loss", "Precision-Recall AUC", "F1-Score", "Brier Score"],
            python_implementation_code="""class LogisticRegression:
    def fit(self, X, y, lr=0.01, epochs=1000):
        self.w = np.zeros(X.shape[1])
        self.b = 0.0
        for _ in range(epochs):
            p = 1 / (1 + np.exp(-(X @ self.w + self.b)))
            self.w -= lr * (X.T @ (p - y)) / len(y)
            self.b -= lr * np.mean(p - y)""",
            example_dataset="Breast Cancer Wisconsin Diagnostic (569 samples, 30 features)",
            practical_project="API Rate-Limit Abuse & Account Takeover Risk Detector with calibrated probability scores.",
            comparison_with_alternatives="Compared to SVM: provides genuine probabilities instead of uncalibrated margin distances.",
            interpretability=InterpretabilityLevel.HIGH,
            optional_libraries=["scikit-learn", "numpy"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="k_nearest_neighbors",
            name="K-Nearest Neighbors (KNN)",
            category=MLCategory.REGRESSION_AND_CLASSIFICATION,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION, MLTaskType.REGRESSION],
            definition="Non-parametric, instance-based lazy learning algorithm that predicts target based on majority vote or distance-weighted average of k closest neighbors.",
            mathematical_foundation="d(x, x') = sqrt(Σ (x_i - x'_i)^2) (Euclidean); Classification: y_hat = mode({y_i | i ∈ N_k(x)}); Regression: y_hat = 1/k Σ y_i.",
            working_principle="Memorizes training points. At inference, computes distances to query point and pools labels from the top-k nearest instances.",
            input_requirements="All features must be numeric and scaled to equal variance to prevent distance distortion.",
            output_format="Discrete class label or continuous numeric average.",
            use_cases=["Product recommendation systems", "Handwriting recognition", "Locality-based imputation", "Anomaly neighbor scoring"],
            advantages=["Zero training phase (lazy learning)", "Adapts naturally to complex multi-modal decision boundaries", "Intuitive local justification"],
            limitations=["Inference cost scales linearly with dataset size O(N)", "Severely degrades in high dimensions (curse of dimensionality)"],
            complexity=ComplexitySpec(training_time="O(1) brute-force or O(n·log n) KD-Tree", inference_time="O(n·p) brute-force or O(k·log n) KD-Tree", space_complexity="O(n·p)"),
            preprocessing_requirements=["Strict MinMax or Standard scaling", "Feature selection / PCA to reduce dimensions (< 20)"],
            training_procedure="Store indexed instances into spatial search structure (KD-Tree or Ball-Tree).",
            evaluation_metrics=["Accuracy", "F1-Score", "Macro Precision", "Mean Absolute Error"],
            python_implementation_code="""class KNNClassifier:
    def __init__(self, k=5): self.k = k
    def fit(self, X, y): self.X, self.y = X, y
    def predict(self, X_q):
        preds = []
        for x in X_q:
            dists = np.linalg.norm(self.X - x, axis=1)
            k_idx = np.argsort(dists)[:self.k]
            preds.append(Counter(self.y[k_idx]).most_common(1)[0][0])
        return np.array(preds)""",
            example_dataset="Iris Flower Dataset (150 samples, 4 features, 3 classes)",
            practical_project="Low-Latency Contextual Code Snippet Recommender based on syntactic token similarity.",
            comparison_with_alternatives="Compared to Naive Bayes: makes zero independence assumptions, but requires storing the entire training set.",
            interpretability=InterpretabilityLevel.HIGH,
            optional_libraries=["scikit-learn", "numpy"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="naive_bayes",
            name="Naive Bayes",
            category=MLCategory.REGRESSION_AND_CLASSIFICATION,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION, MLTaskType.NATURAL_LANGUAGE_PROCESSING],
            definition="Probabilistic classifier based on Bayes' theorem assuming conditional independence among every pair of features given the class label.",
            mathematical_foundation="P(y|x) ∝ P(y) · ∏ P(x_i|y); Gaussian NB: P(x_i|y) = 1/sqrt(2πσ_y^2) · e^(-(x_i - μ_y)^2 / (2σ_y^2)); Multinomial NB: Laplacians.",
            working_principle="Computes class priors and conditional feature distributions; selects class maximizing the posterior probability.",
            input_requirements="Bag-of-words token counts (Multinomial), boolean flags (Bernoulli), or continuous numeric features (Gaussian).",
            output_format="Class prediction and log-posterior probability distribution.",
            use_cases=["Spam and phishing filtering", "Sentiment analysis of reviews", "Document topic categorization", "Real-time intent routing"],
            advantages=["Extremely fast training and microsecond inference", "Handles high-dimensional sparse text remarkably well", "Resilient to irrelevant features"],
            limitations=["Strong conditional independence assumption rarely holds in real-world correlated data", "Zero-frequency problem requires Laplace smoothing"],
            complexity=ComplexitySpec(training_time="O(n·p)", inference_time="O(classes·p)", space_complexity="O(classes·p)"),
            preprocessing_requirements=["Text tokenization and count vectorization", "Laplace add-one smoothing"],
            training_procedure="Count feature occurrences per class (Multinomial) or compute mean and variance per feature per class (Gaussian).",
            evaluation_metrics=["Accuracy", "Multiclass Log-Loss", "Macro F1-Score"],
            python_implementation_code="""class GaussianNaiveBayes:
    def fit(self, X, y):
        self.classes = np.unique(y)
        self.params = {c: (X[y == c].mean(axis=0), X[y == c].var(axis=0) + 1e-9) for c in self.classes}
        self.priors = {c: np.mean(y == c) for c in self.classes}
    def predict(self, X):
        return [max(self.classes, key=lambda c: np.log(self.priors[c]) - 0.5 * np.sum(np.log(2*np.pi*self.params[c][1]) + (x - self.params[c][0])**2 / self.params[c][1])) for x in X]""",
            example_dataset="20 Newsgroups Text Classification (18,846 documents, 20 topics)",
            practical_project="Real-time Developer Bug Report Automated Triage & Department Router.",
            comparison_with_alternatives="Compared to Logistic Regression: trains 10x faster on sparse text, but produces overconfident probability bounds.",
            interpretability=InterpretabilityLevel.HIGH,
            optional_libraries=["scikit-learn", "numpy"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="decision_tree",
            name="Decision Trees (CART)",
            category=MLCategory.REGRESSION_AND_CLASSIFICATION,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION, MLTaskType.REGRESSION],
            definition="Non-parametric supervised model partitioning feature space into orthogonal hyper-rectangles using recursive greedy binary splits.",
            mathematical_foundation="Classification: Split criteria Gini = 1 - Σ p_i^2 or Entropy = -Σ p_i log2(p_i); Regression: Minimize MSE reduction = Variance(parent) - Σ (|child|/|parent| Variance(child)).",
            working_principle="Recursively searches all features and split thresholds to find the boundary maximizing purity gain, terminating at depth or min-sample limits.",
            input_requirements="Accepts mixed numeric and categorical data; invariant to monotonic feature scaling.",
            output_format="Discrete class prediction, leaf probability distribution, or continuous regression value.",
            use_cases=["Credit underwriting rules", "Clinical diagnostic decision flowcharts", "Root cause failure trees", "Customer segmentation rules"],
            advantages=["Visualizable flowchart-like interpretability", "Handles non-linear relationships and feature interactions", "Zero feature scaling required"],
            limitations=["High variance: small data perturbations cause completely different tree structures", "Prone to severe overfitting without pruning"],
            complexity=ComplexitySpec(training_time="O(p·n·log n)", inference_time="O(tree_depth)", space_complexity="O(nodes)"),
            preprocessing_requirements=["Missing value imputation", "Setting max_depth, min_samples_split, and ccp_alpha pruning"],
            training_procedure="Recursively evaluate all feature thresholds, split node on maximum Gini/MSE gain, recurse on child nodes until stopping criteria met.",
            evaluation_metrics=["Gini Impurity", "F1-Score", "RMSE", "Tree Depth & Node Count"],
            python_implementation_code="""class DecisionTreeNode:
    def __init__(self, feature=None, threshold=None, left=None, right=None, value=None):
        self.feature, self.threshold, self.left, self.right, self.value = feature, threshold, left, right, value""",
            example_dataset="UCI Bank Marketing Dataset (45,211 instances, 16 attributes)",
            practical_project="Automated Regulatory Loan Decision & Compliance Reason Generator.",
            comparison_with_alternatives="Compared to Random Forest: single tree is visualizable, whereas Random Forest achieves higher accuracy at the cost of opacity.",
            interpretability=InterpretabilityLevel.HIGH,
            optional_libraries=["scikit-learn"],
        ),

        # ====================================================================
        # B. ENSEMBLE LEARNING (4 Algorithms)
        # ====================================================================
        MLAlgorithmSpecification(
            algorithm_id="random_forest",
            name="Random Forest",
            category=MLCategory.ENSEMBLE_LEARNING,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION, MLTaskType.REGRESSION],
            definition="Bagging ensemble constructing multiple uncorrelated decision trees via bootstrap aggregation and random feature sub-sampling.",
            mathematical_foundation="Prediction: y_hat = 1/B Σ T_b(x) (Regression) or Majority Vote (Classification); Variance reduction: Var(Ensemble) = ρ·σ^2 + (1-ρ)/B·σ^2.",
            working_principle="Trains hundreds of randomized deep trees on bootstrap data slices, picking random feature subsets (sqrt(p)) at each split to de-correlate trees.",
            input_requirements="Tabular data with mixed continuous and discrete features; handles missing values gracefully.",
            output_format="Aggregated class vote, out-of-bag probability score, or continuous ensemble mean.",
            use_cases=["Credit card fraud detection", "Bioinformatics gene selection", "Stock price volatility prediction", "Sensor fault diagnosis"],
            advantages=["Remarkable out-of-the-box accuracy with minimal hyperparameter tuning", "Inherent resistance to overfitting via bagging", "Provides Mean Decrease Impurity feature importance"],
            limitations=["Large model file sizes (hundreds of trees)", "Slow real-time inference latency compared to linear models", "Cannot extrapolate beyond training domain"],
            complexity=ComplexitySpec(training_time="O(B·p_sub·n·log n)", inference_time="O(B·tree_depth)", space_complexity="O(B·nodes)"),
            preprocessing_requirements=["None strictly mandatory; categorical encoding beneficial for speed"],
            training_procedure="Draw B bootstrap samples of size N with replacement. For each sample, grow unpruned tree choosing random subset of features at each split.",
            evaluation_metrics=["Out-Of-Bag (OOB) Score", "ROC-AUC", "Mean Squared Error", "Feature Importance"],
            python_implementation_code="""class SimpleRandomForest:
    def __init__(self, n_estimators=100): self.n_estimators = n_estimators; self.trees = []
    def fit(self, X, y):
        for _ in range(self.n_estimators):
            idx = np.random.choice(len(X), len(X), replace=True)
            # fit decision tree on X[idx], y[idx]""",
            example_dataset="Kaggle Titanic / Forest Covertype Dataset (581,012 samples, 54 features)",
            practical_project="Enterprise Infrastructure Anomaly & Server Crash Predictor.",
            comparison_with_alternatives="Compared to Gradient Boosting: easier to parallelize and less prone to hyperparameter sensitivity, though gradient boosting often achieves higher peak accuracy.",
            interpretability=InterpretabilityLevel.MEDIUM,
            optional_libraries=["scikit-learn"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="gradient_boosting",
            name="Gradient Boosting Machines (GBM)",
            category=MLCategory.ENSEMBLE_LEARNING,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION, MLTaskType.REGRESSION],
            definition="Sequential boosting ensemble fitting shallow decision trees iteratively to the negative gradient (pseudo-residuals) of the loss function.",
            mathematical_foundation="F_m(x) = F_{m-1}(x) + η · h_m(x); Pseudo-residual: r_{im} = - [∂L(y_i, F(x_i)) / ∂F(x_i)]_{F=F_{m-1}}.",
            working_principle="Starts with constant baseline; each subsequent tree corrects the residual errors of the previous ensemble via steepest gradient descent in function space.",
            input_requirements="Dense numerical tabular data; scaled or raw.",
            output_format="Continuous score transformed through link function (e.g. sigmoid or softmax).",
            use_cases=["Search engine ranking (Learning to Rank)", "E-commerce conversion prediction", "Insurance claim pricing", "Energy consumption forecasting"],
            advantages=["State-of-the-art predictive performance on tabular data", "Optimizable against any differentiable custom loss function", "Effective feature interactions"],
            limitations=["Sequential training is harder to parallelize than Random Forest", "Highly sensitive to learning rate and overfitting if over-iterated"],
            complexity=ComplexitySpec(training_time="O(M·p·n·log n)", inference_time="O(M·tree_depth)", space_complexity="O(M·nodes)"),
            preprocessing_requirements=["Missing value handling", "Outlier mitigation", "Categorical target encoding"],
            training_procedure="Initialize F_0(x). For m=1 to M: compute pseudo-residuals, fit tree h_m to residuals, find optimal step multiplier, update F_m = F_{m-1} + η·h_m.",
            evaluation_metrics=["Log-Loss", "RMSE", "Normalized Discounted Cumulative Gain (NDCG)", "Calibration Slope"],
            python_implementation_code="""class SimpleGradientBoosting:
    def fit(self, X, y, M=100, lr=0.1):
        f = np.full(len(y), np.mean(y))
        for _ in range(M):
            residuals = y - f
            # tree = fit_tree(X, residuals)
            # f += lr * tree.predict(X)""",
            example_dataset="Higgs Boson Machine Learning Challenge Dataset (800,000 samples, 30 features)",
            practical_project="Search Relevance & E-Commerce Product Re-Ranking Pipeline.",
            comparison_with_alternatives="Compared to Random Forest: lower bias, higher peak accuracy on tabular benchmarks, but requires careful early stopping.",
            interpretability=InterpretabilityLevel.MEDIUM,
            optional_libraries=["scikit-learn"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="adaboost",
            name="AdaBoost (Adaptive Boosting)",
            category=MLCategory.ENSEMBLE_LEARNING,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.REGRESSION],
            definition="Adaptive boosting technique combining weak learners (typically decision stumps) by exponentially up-weighting misclassified instances after each round.",
            mathematical_foundation="Sample weights: w_{i, m+1} = w_{i, m} · exp(α_m · I(y_i ≠ h_m(x_i))); Learner weight: α_m = 0.5 · ln((1 - ε_m) / ε_m); Final: H(x) = sign(Σ α_m h_m(x)).",
            working_principle="Iteratively focuses subsequent weak learners on previously misclassified samples by inflating their sample weights.",
            input_requirements="Numeric and categorical tabular features; outliers must be cleaned to avoid runaway sample weights.",
            output_format="Weighted majority vote {-1, +1} or bounded continuous prediction.",
            use_cases=["Face detection (Viola-Jones framework)", "Customer default prediction", "Quality control automated optical inspection"],
            advantages=["Theoretically grounded exponential loss minimization", "Minimal parameters to tune (number of estimators)", "Fast weak-learner training"],
            limitations=["Extremely sensitive to noise and mislabeled outliers (assigns exponentially infinite weights)", "Inferior to modern gradient boosting on noisy data"],
            complexity=ComplexitySpec(training_time="O(M·n·p)", inference_time="O(M)", space_complexity="O(M·stump_params)"),
            preprocessing_requirements=["Strict outlier removal", "Binary target encoding {-1, 1}"],
            training_procedure="Initialize uniform sample weights w_i = 1/N. In each round: train weak stump, calculate error ε_m, compute α_m, update and normalize weights w_i.",
            evaluation_metrics=["Exponential Loss", "Classification Accuracy", "F1-Score"],
            python_implementation_code="""class AdaBoostStump:
    def fit(self, X, y, M=50):
        w = np.ones(len(y)) / len(y)
        self.stumps, self.alphas = [], []
        # iteratively train stumps on weighted data""",
            example_dataset="Spambase Dataset (4,601 emails, 57 attributes)",
            practical_project="High-Precision Real-Time Sensor Alert Verification Filter.",
            comparison_with_alternatives="Compared to XGBoost: simpler and faster to explain, but less tolerant of label noise and missing values.",
            interpretability=InterpretabilityLevel.MEDIUM,
            optional_libraries=["scikit-learn"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="xgboost",
            name="XGBoost (Extreme Gradient Boosting)",
            category=MLCategory.ENSEMBLE_LEARNING,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION, MLTaskType.REGRESSION, MLTaskType.TIME_SERIES],
            definition="Highly optimized, scalable distributed gradient boosting framework featuring 2nd-order Taylor loss expansion, tree pruning, and hardware cache optimization.",
            mathematical_foundation="Obj(t) = Σ [g_i · f_t(x_i) + 0.5 · h_i · f_t^2(x_i)] + γ·T + 0.5·λ·Σ w_j^2; 1st order g_i = ∂L/∂y_hat; 2nd order h_i = ∂^2L/∂y_hat^2.",
            working_principle="Employs exact greedy and histogram-based split finding, exact second-order gradients (Newton boosting), shrinkage, column sub-sampling, and sparsity-aware routing.",
            input_requirements="Tabular numerical data; natively supports sparse CSR matrices and missing values.",
            output_format="Continuous scalar, multi-class probability simplex, or ranking relevance score.",
            use_cases=["Kaggle tabular competitions", "Real-time algorithmic trading signals", "Ad click-through rate (CTR) prediction", "Customer lifetime value (LTV)"],
            advantages=["Unsurpassed tabular predictive accuracy", "Native missing value handling and GPU acceleration", "Built-in L1 and L2 regularization prevents overfitting"],
            limitations=["Memory-intensive on massive uncompressed datasets", "Complex hyperparameter space (learning_rate, max_depth, subsample, colsample_bytree, gamma)"],
            complexity=ComplexitySpec(training_time="O(M·depth·n·log n) exact or O(M·depth·n·bins) hist", inference_time="O(M·depth)", space_complexity="O(M·nodes)"),
            preprocessing_requirements=["Target encoding for categorical values", "No scaling required"],
            training_procedure="Build histogram of features, compute 1st (g_i) and 2nd (h_i) order gradients for all samples, construct tree maximizing split gain, prune backward with γ, apply learning rate.",
            evaluation_metrics=["Log-Loss", "ROC-AUC", "RMSE", "SHAP feature attributions"],
            python_implementation_code="""import xgboost as xgb
model = xgb.XGBClassifier(n_estimators=100, learning_rate=0.05, max_depth=6, subsample=0.8, colsample_bytree=0.8)
# model.fit(X_train, y_train)""",
            example_dataset="Santander Customer Transaction Prediction (200,000 samples, 200 anonymized features)",
            practical_project="High-Frequency Financial Transaction Fraud & Anti-Money Laundering Detection Engine.",
            comparison_with_alternatives="Compared to standard GBM: 10x faster due to histogram binning and cache-aware access, with superior regularization.",
            interpretability=InterpretabilityLevel.MEDIUM,
            optional_libraries=["xgboost", "scikit-learn"],
        ),

        # ====================================================================
        # C. CLUSTERING AND DIMENSIONALITY REDUCTION (5 Algorithms)
        # ====================================================================
        MLAlgorithmSpecification(
            algorithm_id="k_means",
            name="K-Means Clustering",
            category=MLCategory.CLUSTERING_AND_DIMENSIONALITY,
            supported_tasks=[MLTaskType.CLUSTERING],
            definition="Unsupervised partitioning algorithm clustering N observations into K Voronoi cells each belonging to cluster with nearest mean centroid.",
            mathematical_foundation="Objective: Minimize Inertia J = Σ_{k=1}^K Σ_{x ∈ C_k} ||x - μ_k||^2; Centroid update: μ_k = 1/|C_k| Σ_{x ∈ C_k} x.",
            working_principle="Initializes K centroids (K-Means++). Alternates between: 1. Assign each point to closest centroid. 2. Recompute centroids as cluster means. Stops at convergence.",
            input_requirements="Continuous numerical features, standardized to equal scale; spherical isotropic cluster assumption.",
            output_format="Discrete cluster assignment vector C ∈ {1, ..., K}^N and K cluster centroids.",
            use_cases=["Customer marketing segmentation", "Image color quantization", "Document clustering", "Feature pre-clustering"],
            advantages=["Linear scalability O(N) with fast convergence", "Intuitive Voronoi geometric interpretation", "K-Means++ initialization eliminates poor local minima"],
            limitations=["Must specify K a priori", "Assumes spherical clusters of equal size; fails on concentric circles or elongated crescents", "Highly sensitive to outliers"],
            complexity=ComplexitySpec(training_time="O(iterations · K · n · p)", inference_time="O(K · p)", space_complexity="O(K · p + n)"),
            preprocessing_requirements=["Strict Standard scaling (z-score)", "Outlier removal", "Dimensionality reduction (PCA) if p > 50"],
            training_procedure="1. K-Means++ seed initialization. 2. Assign samples to argmin_k ||x_i - μ_k||. 3. Recompute μ_k. 4. Check tolerance ||μ_new - μ_old|| < ε.",
            evaluation_metrics=["Silhouette Score", "Davies-Bouldin Index", "Calinski-Harabasz Score", "Inertia (Elbow Method)"],
            python_implementation_code="""class KMeans:
    def __init__(self, k=3, max_iter=300): self.k, self.max_iter = k, max_iter
    def fit(self, X):
        self.centroids = X[np.random.choice(len(X), self.k, replace=False)]
        for _ in range(self.max_iter):
            dists = np.linalg.norm(X[:, None] - self.centroids, axis=2)
            labels = np.argmin(dists, axis=1)
            new_c = np.array([X[labels == i].mean(axis=0) if np.any(labels == i) else self.centroids[i] for i in range(self.k)])
            if np.allclose(self.centroids, new_c): break
            self.centroids = new_c
        return labels""",
            example_dataset="Mall Customer Segmentation Dataset (200 records, 4 features)",
            practical_project="Automated User Behavioral Cohort & Subscription Tier Discovery Service.",
            comparison_with_alternatives="Compared to DBSCAN: faster and fixed number of clusters, but cannot identify arbitrary non-convex geometries.",
            interpretability=InterpretabilityLevel.HIGH,
            optional_libraries=["scikit-learn", "numpy"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="hierarchical_clustering",
            name="Hierarchical Clustering (Agglomerative)",
            category=MLCategory.CLUSTERING_AND_DIMENSIONALITY,
            supported_tasks=[MLTaskType.CLUSTERING],
            definition="Bottom-up agglomerative clustering building a nested hierarchy of clusters visualized as a dendrogram without specifying K initially.",
            mathematical_foundation="Linkage criteria: Ward: Minimize variance increase ΔESS; Complete: max d(u, v); Average: mean d(u, v); Single: min d(u, v).",
            working_principle="Starts with each point as its own cluster. Iteratively merges the two closest clusters according to linkage distance until a single cluster remains.",
            input_requirements="Distance matrix or continuous feature matrix; scaled features.",
            output_format="Hierarchical dendrogram tree and cluster partitions at selected cut height.",
            use_cases=["Phylogenetic gene sequencing", "Taxonomic document categorization", "Geographic store clustering", "Social network community hierarchy"],
            advantages=["Produces visual dendrogram showing nested taxonomy", "Does not require specifying K in advance", "Ward linkage produces balanced, compact clusters"],
            limitations=["Computationally prohibitive for large datasets O(N^2) space, O(N^3) naive time", "Irreversible: once two points merge, they cannot be split"],
            complexity=ComplexitySpec(training_time="O(n^2 · log n) with priority queue", inference_time="O(n)", space_complexity="O(n^2) distance matrix"),
            preprocessing_requirements=["Standard scaling", "Sub-sampling if dataset N > 20,000"],
            training_procedure="Construct pairwise distance matrix, iteratively find minimal linkage entry, merge clusters, update distance matrix row/col, record dendrogram linkage.",
            evaluation_metrics=["Cophenetic Correlation Coefficient", "Silhouette Score", "Dendrogram Tree Depth"],
            python_implementation_code="""from scipy.cluster.hierarchy import dendrogram, linkage
# Z = linkage(X, method='ward')
# clusters = fcluster(Z, t=k, criterion='maxclust')""",
            example_dataset="USArrests Violent Crime Rates Dataset (50 states, 4 variables)",
            practical_project="Software Engineering Microservice Domain Taxonomy & Architecture Visualizer.",
            comparison_with_alternatives="Compared to K-Means: gives multi-level hierarchical insight, but is substantially slower on datasets exceeding 10,000 samples.",
            interpretability=InterpretabilityLevel.HIGH,
            optional_libraries=["scipy", "scikit-learn"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="dbscan",
            name="DBSCAN (Density-Based Spatial Clustering)",
            category=MLCategory.CLUSTERING_AND_DIMENSIONALITY,
            supported_tasks=[MLTaskType.CLUSTERING],
            definition="Density-based clustering grouping points closely packed together while marking points in low-density regions as noise/outliers.",
            mathematical_foundation="Core point: |N_ε(p)| ≥ MinPts; Directly density-reachable: q ∈ N_ε(p) where p is core; Density-connected: p and q reachable from common core o.",
            working_principle="Grows clusters by chaining density-connected core points. Points outside any ε-neighborhood of a core point are flagged as noise (-1).",
            input_requirements="Spatial or standardized numerical coordinates; appropriate metric choice (Euclidean, Haversine for GIS).",
            output_format="Cluster labels where -1 indicates anomaly/noise.",
            use_cases=["GPS trajectory anomaly detection", "Cybersecurity port scan cluster identification", "Astronomical star cluster grouping", "Outlier rejection"],
            advantages=["Discovers clusters of arbitrary non-convex shapes (donuts, spirals)", "No need to specify number of clusters K", "Robust built-in anomaly detection"],
            limitations=["Fails when clusters have vastly different densities (use HDBSCAN)", "Sensitive to choice of ε (epsilon) and MinPts distance parameters"],
            complexity=ComplexitySpec(training_time="O(n · log n) with KD-Tree or O(n^2) brute force", inference_time="O(n)", space_complexity="O(n)"),
            preprocessing_requirements=["k-distance graph heuristic to select ε", "Standard scaling"],
            training_procedure="For each unvisited point p: query ε-neighborhood. If size ≥ MinPts, create new cluster and expand recursively; else mark as noise.",
            evaluation_metrics=["Silhouette Score (on non-noise)", "Noise Ratio Pct", "Density Connected Component Count"],
            python_implementation_code="""class SimpleDBSCAN:
    def __init__(self, eps=0.5, min_samples=5): self.eps, self.min_samples = eps, min_samples
    def fit(self, X):
        # find core points and expand density clusters""",
            example_dataset="Synthetic Two Moons / Concentric Circles (1,000 samples)",
            practical_project="Autonomous Network Intrusion & DDoS Signature Extraction Filter.",
            comparison_with_alternatives="Compared to K-Means: excels on irregular shapes and flags outliers, whereas K-Means forces every outlier into a cluster.",
            interpretability=InterpretabilityLevel.MEDIUM,
            optional_libraries=["scikit-learn"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="pca",
            name="Principal Component Analysis (PCA)",
            category=MLCategory.CLUSTERING_AND_DIMENSIONALITY,
            supported_tasks=[MLTaskType.DIMENSIONALITY_REDUCTION],
            definition="Unsupervised orthogonal linear transformation projecting data onto directions of maximum variance (principal components).",
            mathematical_foundation="Sample Covariance: Σ = 1/(N-1) X_c^T X_c; Eigen-decomposition: Σ v_i = λ_i v_i or SVD: X_c = U Σ V^T; Projection: Z = X_c · V_k.",
            working_principle="Finds orthogonal eigenvectors of the covariance matrix corresponding to the largest eigenvalues, projecting high-dimensional data onto lower-dimensional subspace.",
            input_requirements="Zero-mean continuous numerical data; linear correlation among features.",
            output_format="Projected coordinate matrix Z ∈ ℝ^{N × k} and explained variance ratio vector.",
            use_cases=["Data visualization (2D/3D projection)", "Noise filtering before model training", "Image compression (Eigenfaces)", "Collinearity elimination"],
            advantages=["Unsupervised, non-iterative, closed-form SVD solution", "Eliminates multi-collinearity completely by creating orthogonal features", "Preserves global variance structure"],
            limitations=["Linear transformation cannot capture complex non-linear manifolds (use t-SNE or UMAP)", "Transformed components lose direct feature interpretability"],
            complexity=ComplexitySpec(training_time="O(p^2 · n + p^3) or O(k · n · p) randomized SVD", inference_time="O(k · p)", space_complexity="O(k · p)"),
            preprocessing_requirements=["Strict Zero-mean centering and unit variance standardization"],
            training_procedure="Center matrix X. Compute SVD of centered matrix. Truncate right singular vectors V to top-k components.",
            evaluation_metrics=["Explained Variance Ratio", "Cumulative Explained Variance (e.g. 95% threshold)", "Reconstruction MSE"],
            python_implementation_code="""class PCA:
    def __init__(self, k=2): self.k = k
    def fit_transform(self, X):
        X_c = X - np.mean(X, axis=0)
        U, S, Vt = np.linalg.svd(X_c, full_matrices=False)
        self.components = Vt[:self.k]
        return X_c @ self.components.T""",
            example_dataset="MNIST Handwritten Digits (70,000 samples, 784 dimensions reduced to 50)",
            practical_project="High-Dimensional Embedding Dimensionality Compression & Interactive 3D Visualizer.",
            comparison_with_alternatives="Compared to Autoencoders: linear and deterministic with no training hyperparameters, but Autoencoders model non-linear surfaces.",
            interpretability=InterpretabilityLevel.MEDIUM,
            optional_libraries=["numpy", "scikit-learn"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="gmm",
            name="Gaussian Mixture Models (GMM)",
            category=MLCategory.CLUSTERING_AND_DIMENSIONALITY,
            supported_tasks=[MLTaskType.CLUSTERING, MLTaskType.DENSITY_ESTIMATION],
            definition="Probabilistic model assuming data points are generated from a mixture of a finite number of Gaussian distributions with unknown parameters.",
            mathematical_foundation="p(x) = Σ_{k=1}^K π_k · N(x | μ_k, Σ_k); Solved via Expectation-Maximization (EM): E-step: γ_ik = P(z=k|x_i); M-step: Update π_k, μ_k, Σ_k.",
            working_principle="Assigns soft probabilistic membership to clusters. Alternates between calculating responsibility weights (E-step) and re-estimating mean and covariance (M-step).",
            input_requirements="Continuous numerical features, standardized; suitable for ellipsoidal cluster geometry.",
            output_format="Soft posterior probability matrix P ∈ [0, 1]^{N × K} and density likelihood.",
            use_cases=["Speech recognition (Acoustic modeling)", "Soft customer segmentation", "Multimodal anomaly detection", "Generative synthetic data sampling"],
            advantages=["Provides soft probabilistic cluster memberships rather than hard assignments", "Models ellipsoidal clusters with arbitrary covariance orientations", "Acts as density estimator"],
            limitations=["Prone to local optima; highly dependent on initialization", "Covariance matrix estimation can become singular if cluster collapses to single point"],
            complexity=ComplexitySpec(training_time="O(iterations · K · n · p^2)", inference_time="O(K · p^2)", space_complexity="O(K · p^2)"),
            preprocessing_requirements=["Standard scaling", "Regularization factor added to covariance diagonal (cov_prior)"],
            training_procedure="Initialize parameters with K-Means. Iterate EM steps: 1. E-step: compute responsibilities γ_ik. 2. M-step: update weights, means, and covariances. Stop at log-likelihood plateau.",
            evaluation_metrics=["Bayesian Information Criterion (BIC)", "Akaike Information Criterion (AIC)", "Log-Likelihood"],
            python_implementation_code="""from sklearn.mixture import GaussianMixture
# gmm = GaussianMixture(n_components=3, covariance_type='full')
# gmm.fit(X); probs = gmm.predict_proba(X)""",
            example_dataset="Old Faithful Geyser Eruptions (272 observations, 2 features)",
            practical_project="Multi-Modal Cloud Latency Distribution & Outlier Spike Profiler.",
            comparison_with_alternatives="Compared to K-Means: K-Means is a special constrained case of GMM with isotropic spherical covariance and hard assignments.",
            interpretability=InterpretabilityLevel.MEDIUM,
            optional_libraries=["scikit-learn"],
        ),

        # ====================================================================
        # D. DEEP LEARNING (6 Algorithms)
        # ====================================================================
        MLAlgorithmSpecification(
            algorithm_id="mlp",
            name="Multilayer Perceptron (MLP)",
            category=MLCategory.DEEP_LEARNING,
            supported_tasks=[MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION, MLTaskType.REGRESSION],
            definition="Foundational feedforward artificial neural network consisting of an input layer, one or more non-linear hidden layers, and an output layer trained via backpropagation.",
            mathematical_foundation="a^{(l)} = σ(W^{(l)} · a^{(l-1)} + b^{(l)}); Backpropagation: δ^{(l)} = (W^{(l+1)T} · δ^{(l+1)}) ⊙ σ'(z^{(l)}); Gradient: ∂L/∂W^{(l)} = δ^{(l)} · (a^{(l-1)})^T.",
            working_principle="Propagates input activations forward through affine transforms and non-linearities (ReLU, GELU). Calculates loss gradient via chain rule and updates weights with Adam.",
            input_requirements="Normalized numerical tensors; categorical variables one-hot encoded or embedded.",
            output_format="Target tensor (continuous values, logits, or probability distribution).",
            use_cases=["Tabular deep learning", "Universal non-linear function approximation", "Feature representation extraction", "Complex sensor fusion"],
            advantages=["Universal Approximation Theorem guarantees capability to approximate any continuous function", "Flexible architecture design", "Seamless GPU acceleration"],
            limitations=["Prone to overfitting on small tabular datasets compared to XGBoost", "Requires substantial tuning (depth, width, dropout, weight decay, learning rate)"],
            complexity=ComplexitySpec(training_time="O(epochs · n · Σ(dim_l · dim_{l+1}))", inference_time="O(Σ(dim_l · dim_{l+1}))", space_complexity="O(total_parameters)"),
            preprocessing_requirements=["Strict Standard or MinMax scaling", "Dropout and Batch Normalization for regularization"],
            training_procedure="1. Forward pass computing layer activations. 2. Evaluate loss. 3. Backpropagate error gradients. 4. Update parameters with Adam optimizer. 5. Early stopping on validation loss.",
            evaluation_metrics=["Cross-Entropy Loss", "MSE", "Accuracy", "Gradient Norm"],
            python_implementation_code="""import torch
import torch.nn as nn
class MLP(nn.Module):
    def __init__(self, in_dim, hidden_dim, out_dim):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden_dim), nn.ReLU(), nn.BatchNorm1d(hidden_dim),
            nn.Linear(hidden_dim, out_dim)
        )
    def forward(self, x): return self.net(x)""",
            example_dataset="Credit Card Fraud Detection (284,807 transactions, 30 features)",
            practical_project="Real-time Complex Telemetry Anomaly & Hardware Failure Classification Engine.",
            comparison_with_alternatives="Compared to XGBoost: XGBoost typically outperforms MLP on tabular data; MLP excels when integrated with multi-modal embeddings.",
            interpretability=InterpretabilityLevel.LOW,
            optional_libraries=["torch", "scikit-learn"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="cnn",
            name="Convolutional Neural Network (CNN)",
            category=MLCategory.DEEP_LEARNING,
            supported_tasks=[MLTaskType.COMPUTER_VISION, MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION],
            definition="Deep learning architecture specialized for grid-structured topology (images, spectrograms) utilizing parameter sharing and translation equivariance.",
            mathematical_foundation="2D Convolution: S(i, j) = (I * K)(i, j) = Σ_m Σ_n I(i-m, j-n) K(m, n); Pooling: MaxPool(S) = max_{m, n} S(i+m, j+n); Equivariance: f(g(x)) = g(f(x)).",
            working_principle="Slides learnable 2D filter kernels across spatial dimensions to detect hierarchical local features: edges -> textures -> object parts -> whole objects.",
            input_requirements="3D/4D tensors [Batch, Channels, Height, Width]; pixel normalization [0, 1] or mean-subtracted.",
            output_format="Spatial feature maps, bounding boxes, segmentation masks, or class logits.",
            use_cases=["Medical imaging (X-ray, MRI diagnosis)", "Autonomous vehicle obstacle perception", "Facial recognition and biometric identity", "Satellite imagery land use"],
            advantages=["Parameter sharing dramatically reduces parameter count compared to fully-connected nets", "Translation invariance preserves detection regardless of object location"],
            limitations=["High GPU memory footprint during high-resolution training", "Vulnerable to adversarial pixel noise perturbations"],
            complexity=ComplexitySpec(training_time="O(epochs · n · Σ(C_in · C_out · K_h · K_w · H_out · W_out))", inference_time="O(FLOPs)", space_complexity="O(kernel_weights)"),
            preprocessing_requirements=["Image resizing, center cropping", "Channel standardization (e.g. ImageNet mean/std)", "Data augmentation (flips, rotations)"],
            training_procedure="Initialize weights (He/Kaiming). Forward pass through Conv2d, BatchNorm, ReLU, and MaxPool stages. Train with AdamW or SGD with cosine annealing schedule.",
            evaluation_metrics=["Top-1 / Top-5 Accuracy", "Mean Average Precision (mAP)", "Intersection over Union (IoU)"],
            python_implementation_code="""import torch.nn as nn
class SimpleCNN(nn.Module):
    def __init__(self, num_classes=10):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.AdaptiveAvgPool2d((1, 1))
        )
        self.fc = nn.Linear(64, num_classes)""",
            example_dataset="CIFAR-10 / ImageNet-1K (1.2M natural images, 1,000 classes)",
            practical_project="Automated Silicon Wafer Defect & PCB Assembly Visual Quality Assurance Pipeline.",
            comparison_with_alternatives="Compared to Vision Transformers (ViT): CNNs converge faster on small/medium datasets due to strong inductive bias.",
            interpretability=InterpretabilityLevel.LOW,
            optional_libraries=["torch", "torchvision"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="rnn",
            name="Recurrent Neural Networks & LSTM",
            category=MLCategory.DEEP_LEARNING,
            supported_tasks=[MLTaskType.TIME_SERIES, MLTaskType.NATURAL_LANGUAGE_PROCESSING],
            definition="Class of neural networks designed for sequential data processing where connections form directed cycles, maintaining an internal hidden state memory across time.",
            mathematical_foundation="Vanilla RNN: h_t = tanh(W_hh · h_{t-1} + W_xh · x_t + b_h); LSTM: Forget f_t = σ(W_f · [h_{t-1}, x_t]); Input i_t = σ(W_i · [h_{t-1}, x_t]); Cell C_t = f_t ⊙ C_{t-1} + i_t ⊙ tanh(...).",
            working_principle="Iterates through sequence step by step, updating memory gates to selectively retain or forget historical context, mitigating vanishing gradients.",
            input_requirements="3D sequential tensors [Batch, Sequence_Length, Features]; zero-padded or packed sequences.",
            output_format="Step-by-step sequential predictions or final sequence context embedding.",
            use_cases=["Server telemetry metrics forecasting", "Sensor temporal stream monitoring", "Speech-to-text acoustic modeling", "Financial stock ticker temporal regression"],
            advantages=["Processes arbitrary length sequence inputs", "LSTM gating architecture maintains memory across hundreds of historical time steps"],
            limitations=["Sequential nature prevents horizontal parallelization during training", "Transformers largely supersede LSTMs on long text context"],
            complexity=ComplexitySpec(training_time="O(epochs · seq_len · hidden_dim^2)", inference_time="O(seq_len · hidden_dim^2)", space_complexity="O(hidden_dim^2)"),
            preprocessing_requirements=["Sequence truncation and padding", "Sliding window framing for time-series forecasting"],
            training_procedure="Backpropagation Through Time (BPTT). Gradient clipping to prevent exploding gradients.",
            evaluation_metrics=["Perplexity", "Mean Absolute Scaled Error (MASE)", "RMSE", "BLEU"],
            python_implementation_code="""import torch.nn as nn
class LSTMForecaster(nn.Module):
    def __init__(self, in_features, hidden_dim, out_steps):
        super().__init__()
        self.lstm = nn.LSTM(in_features, hidden_dim, batch_first=True, num_layers=2)
        self.fc = nn.Linear(hidden_dim, out_steps)
    def forward(self, x):
        _, (h_n, _) = self.lstm(x)
        return self.fc(h_n[-1])""",
            example_dataset="Electricity Load Forecasting Dataset (370 clients, hourly records over 4 years)",
            practical_project="Industrial IoT Sensor Degradation & Predictive Maintenance Forecaster.",
            comparison_with_alternatives="Compared to Transformers: lower memory consumption on streaming embedded microcontrollers with strictly sequential inputs.",
            interpretability=InterpretabilityLevel.LOW,
            optional_libraries=["torch"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="autoencoder",
            name="Autoencoders (Dense & Variational)",
            category=MLCategory.DEEP_LEARNING,
            supported_tasks=[MLTaskType.DIMENSIONALITY_REDUCTION, MLTaskType.REPRESENTATION_LEARNING],
            definition="Unsupervised neural network trained to reconstruct its input through a constrained low-dimensional bottleneck latent representation.",
            mathematical_foundation="Encoder: z = f_θ(x); Decoder: x_hat = g_ϕ(z); Loss: L(x, x_hat) = ||x - x_hat||^2; VAE Loss: E[log p(x|z)] - D_KL(q(z|x) || p(z)).",
            working_principle="Forces data through an informational bottleneck, discarding high-frequency noise and learning the intrinsic low-dimensional manifold coordinates.",
            input_requirements="Normalized continuous tensors; no ground-truth targets required.",
            output_format="Reconstructed input tensor and continuous bottleneck latent vector z ∈ ℝ^d.",
            use_cases=["Zero-day cyber anomaly detection via reconstruction error", "Drug molecular design (VAE)", "Image denoising", "Data compression"],
            advantages=["Learns non-linear dimensionality reduction surfaces that PCA cannot capture", "Reconstruction error provides an unsupervised anomaly metric"],
            limitations=["Can learn trivial identity mappings if bottleneck capacity is unconstrained", "Blurs fine details in image reconstruction compared to diffusion models"],
            complexity=ComplexitySpec(training_time="O(epochs · n · Σ parameters)", inference_time="O(encoder_params + decoder_params)", space_complexity="O(parameters)"),
            preprocessing_requirements=["MinMax normalization to [0, 1] range to match Sigmoid reconstruction layer"],
            training_procedure="Minimize reconstruction error ||x - Decoder(Encoder(x))||^2 using Adam. For VAEs, use reparameterization trick z = μ + σ ⊙ ε.",
            evaluation_metrics=["Reconstruction MSE", "KL Divergence", "Reconstruction Anomaly Threshold"],
            python_implementation_code="""import torch.nn as nn
class Autoencoder(nn.Module):
    def __init__(self, in_dim, latent_dim):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(in_dim, 64), nn.ReLU(), nn.Linear(64, latent_dim))
        self.decoder = nn.Sequential(nn.Linear(latent_dim, 64), nn.ReLU(), nn.Linear(64, in_dim))
    def forward(self, x): return self.decoder(self.encoder(x))""",
            example_dataset="Credit Card Unsupervised Fraud Benchmark (99.8% normal transactions)",
            practical_project="Zero-Day Production API Payload Anomaly & Intrusion Detection System.",
            comparison_with_alternatives="Compared to PCA: captures non-linear manifold topologies, but requires iterative gradient optimization.",
            interpretability=InterpretabilityLevel.LOW,
            optional_libraries=["torch"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="transformers",
            name="Transformers & Self-Attention",
            category=MLCategory.DEEP_LEARNING,
            supported_tasks=[MLTaskType.NATURAL_LANGUAGE_PROCESSING, MLTaskType.COMPUTER_VISION, MLTaskType.TIME_SERIES],
            definition="Architecture based entirely on Multi-Head Scaled Dot-Product Self-Attention and feedforward networks, dispensing with recurrence and convolution.",
            mathematical_foundation="Attention(Q, K, V) = softmax((Q · K^T) / sqrt(d_k)) · V; MultiHead(Q,K,V) = Concat(head_1, ..., head_h) · W_O; FeedForward(x) = GELU(x·W1 + b1)·W2 + b2.",
            working_principle="Computes pairwise attention weights across all tokens in parallel, dynamically weighting relevant context regardless of token distance.",
            input_requirements="Token ID sequences mapped through learned embeddings and positional encodings.",
            output_format="Token logits, context embeddings, or generated continuation tokens.",
            use_cases=["Large Language Models (code generation, summarization)", "Code understanding & AST semantic mapping", "Vision Transformers (ViT)", "Genomics DNA sequencing"],
            advantages=["Quadratic or flash-linear parallelization across GPUs", "Unmatched modeling of long-range semantic dependencies", "Pre-trained foundation models enable zero-shot transfer"],
            limitations=["Memory complexity scales quadratically O(L^2) with sequence length without FlashAttention", "Enormous compute requirements for pre-training"],
            complexity=ComplexitySpec(training_time="O(layers · (seq_len^2 · d + seq_len · d^2))", inference_time="O(seq_len · d^2) with KV-cache", space_complexity="O(parameters + KV_cache)"),
            preprocessing_requirements=["Byte-Pair Encoding (BPE) or WordPiece tokenization", "Causal attention masking for autoregressive models"],
            training_procedure="Self-supervised pre-training (Masked Language Modeling or Causal Autoregressive Next-Token Prediction) followed by supervised fine-tuning (SFT) and RLHF/DPO.",
            evaluation_metrics=["Cross-Entropy Loss", "Perplexity", "ROUGE-1/2/L", "Pass@1 (Code Generation)"],
            python_implementation_code="""import torch.nn as nn
class TransformerBlock(nn.Module):
    def __init__(self, d_model, nhead):
        super().__init__()
        self.attn = nn.MultiheadAttention(d_model, nhead, batch_first=True)
        self.ff = nn.Sequential(nn.Linear(d_model, 4*d_model), nn.GELU(), nn.Linear(4*d_model, d_model))
        self.norm1 = nn.LayerNorm(d_model); self.norm2 = nn.LayerNorm(d_model)
    def forward(self, x):
        x = x + self.attn(self.norm1(x), self.norm1(x), self.norm1(x))[0]
        return x + self.ff(self.norm2(x))""",
            example_dataset="OpenWebText / GitHub Code Corpus (Billions of tokens)",
            practical_project="Intelligent Codebase Semantic Search, Refactoring, and Autonomous Patch Generator.",
            comparison_with_alternatives="Compared to LSTM: completely parallelizable and far superior contextual comprehension, but requires higher memory bandwidth.",
            interpretability=InterpretabilityLevel.LOW,
            optional_libraries=["torch"],
        ),
        MLAlgorithmSpecification(
            algorithm_id="gnn",
            name="Graph Neural Networks (GCN / GAT)",
            category=MLCategory.DEEP_LEARNING,
            supported_tasks=[MLTaskType.GRAPH_ANALYSIS, MLTaskType.BINARY_CLASSIFICATION, MLTaskType.MULTICLASS_CLASSIFICATION],
            definition="Deep learning architecture operating directly on relational graph structures using iterative neighborhood message passing and node feature aggregation.",
            mathematical_foundation="Message Passing: m_v^{(k)} = AGGREGATE({MSG(h_u^{(k-1)}, h_v^{(k-1)}, e_{uv}) : u ∈ N(v)}); Node Update: h_v^{(k)} = UPDATE(h_v^{(k-1)}, m_v^{(k)}); GCN: H^{(l+1)} = σ(D_tilde^(-1/2) · A_tilde · D_tilde^(-1/2) · H^{(l)} · W^{(l)}).",
            working_principle="Each node aggregates feature embeddings from its immediate topological neighbors; stacking K layers aggregates information from K-hop neighborhoods.",
            input_requirements="Adjacency matrix (or sparse edge index [2, E]) and node feature matrix X ∈ ℝ^{N × F}.",
            output_format="Node embeddings, edge predictions (link prediction), or whole-graph classification vectors.",
            use_cases=["Codebase AST dependency analysis", "Social network fraud rings", "Molecular drug property prediction", "Knowledge graph link completion"],
            advantages=["Natively models non-Euclidean topologies and irregular relational dependencies", "Permutation invariant to node ordering"],
            limitations=["Over-smoothing: stacking too many layers (> 4) causes all node representations to become identical", "Scalability challenges on giant single graphs (requires GraphSAGE mini-batching)"],
            complexity=ComplexitySpec(training_time="O(layers · (|E| · F + |V| · F^2))", inference_time="O(|E| · F)", space_complexity="O(|V| · F + |E|)"),
            preprocessing_requirements=["Sparse edge index construction", "Self-loop addition and degree matrix normalization"],
            training_procedure="Construct graph tensor. Propagate layer-wise normalized message passing. Compute node classification loss (Cross-Entropy) or edge prediction loss (BCE with negative sampling).",
            evaluation_metrics=["ROC-AUC (Link Prediction)", "Node Macro F1", "Mean Reciprocal Rank (MRR)"],
            python_implementation_code="""import torch
import torch.nn as nn
class SimpleGCNLayer(nn.Module):
    def __init__(self, in_features, out_features):
        super().__init__()
        self.linear = nn.Linear(in_features, out_features)
    def forward(self, x, adj_norm):
        # H = sigma(A_norm @ X @ W)
        return torch.relu(adj_norm @ self.linear(x))""",
            example_dataset="Cora Citation Network (2,708 scientific publications, 5,429 citation edges)",
            practical_project="Autonomous Software Architecture Dependency Drift & Circular Coupling Predictor.",
            comparison_with_alternatives="Compared to standard MLP: captures relational graph connectivity, whereas MLP treats samples as completely independent.",
            interpretability=InterpretabilityLevel.LOW,
            optional_libraries=["torch"],
        ),
    ]

    return {algo.algorithm_id: algo for algo in algos}
