"""OpenClone Expanded EngineeringRegistry covering Software, AI, ML, Data Science, Data Eng, MLOps, Infra & Research."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class DepartmentSpec:
    department_id: str
    name: str
    pillar: str
    specializations: List[str] = field(default_factory=list)
    skills: List[str] = field(default_factory=list)
    agents: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    execution_policy: str = "standard"
    evaluation_criteria: List[str] = field(default_factory=lambda: ["tests_pass", "evidence_recorded"])
    version: str = "2.0.0"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "department_id": self.department_id,
            "name": self.name,
            "pillar": self.pillar,
            "specializations": list(self.specializations),
            "skills": list(self.skills),
            "agents": list(self.agents),
            "tools": list(self.tools),
            "dependencies": list(self.dependencies),
            "execution_policy": self.execution_policy,
            "evaluation_criteria": list(self.evaluation_criteria),
            "version": self.version,
        }


class EngineeringRegistry:
    """Centralized, extensible registry of all OpenClone engineering pillars and departments."""

    def __init__(self) -> None:
        self._departments: Dict[str, DepartmentSpec] = {}
        self._populate_defaults()

    def register(self, spec: DepartmentSpec) -> None:
        if not spec.department_id or not spec.name:
            raise ValueError("DepartmentSpec requires department_id and name.")
        self._departments[spec.department_id] = spec

    def get(self, department_id: str) -> Optional[DepartmentSpec]:
        return self._departments.get(department_id)

    def discover(self, pillar: Optional[str] = None, specialization: Optional[str] = None) -> List[DepartmentSpec]:
        results: List[DepartmentSpec] = []
        for dept in self._departments.values():
            if pillar and dept.pillar.lower() != pillar.lower():
                continue
            if specialization and not any(specialization.lower() in s.lower() for s in dept.specializations):
                continue
            results.append(dept)
        return results

    def list_all(self) -> List[DepartmentSpec]:
        return list(self._departments.values())

    def resolve_dependencies(self, department_id: str) -> List[str]:
        visited: List[str] = []
        stack = [department_id]
        while stack:
            cur = stack.pop(0)
            spec = self._departments.get(cur)
            if not spec:
                continue
            for dep in spec.dependencies:
                if dep not in visited:
                    visited.append(dep)
                    stack.append(dep)
        return visited

    def _populate_defaults(self) -> None:
        specs = [
            DepartmentSpec(
                department_id="software-engineering",
                name="Software Engineering",
                pillar="SOFTWARE ENGINEERING",
                specializations=[
                    "Software Architecture", "Frontend Engineering", "Backend Engineering",
                    "Full-Stack Engineering", "Database Engineering", "API Engineering",
                    "Mobile Engineering", "UI/UX Engineering", "Performance Engineering",
                    "Testing Engineering", "Security Engineering",
                ],
                skills=["architecture-design", "frontend-engineering", "backend-engineering", "database-engineering", "api-engineering", "ui-ux-engineering", "testing-verification", "security-engineering"],
                agents=["software-architecture-agent", "frontend-agent", "backend-agent", "database-agent", "security-agent", "test-qa-agent"],
                tools=["pytest", "git", "openclone-mcp"],
                dependencies=[],
                evaluation_criteria=["unit_tests_pass", "security_checks_pass", "anti_slop_verified"],
            ),
            DepartmentSpec(
                department_id="ai-engineering",
                name="AI Engineering",
                pillar="AI ENGINEERING",
                specializations=[
                    "AI Engineering", "LLM Engineering", "Generative AI Engineering",
                    "Prompt Engineering", "Context Engineering", "Agent Engineering",
                    "Harness Engineering", "RAG Engineering", "NLP Engineering",
                    "Computer Vision", "Multimodal AI", "Reinforcement Learning", "AI Evaluation",
                ],
                skills=["ai-engineering", "agent-engineering", "harness-engineering", "loop-engineering"],
                agents=["ai-engineering-agent", "prompt-engineering-agent"],
                tools=["openclone-mcp", "context7", "mie-providers"],
                dependencies=["software-engineering"],
                evaluation_criteria=["prompt_eval_pass", "harness_bounded_execution"],
            ),
            DepartmentSpec(
                department_id="machine-learning-engineering",
                name="Machine Learning Engineering",
                pillar="MACHINE LEARNING ENGINEERING",
                specializations=[
                    "Machine Learning Fundamentals", "Data Preprocessing", "Feature Engineering",
                    "Model Development", "Model Training", "Model Evaluation",
                    "Hyperparameter Optimization", "Deep Learning", "Model Deployment",
                    "Model Monitoring", "Model Lifecycle Management",
                ],
                skills=["ai-engineering", "data-engineering"],
                agents=["ml-engineering-agent"],
                tools=["ml-engine", "python", "numpy", "pandas", "scikit-learn", "pytorch"],
                dependencies=["data-engineering", "software-engineering"],
                evaluation_criteria=["model_metrics_verified", "reproducibility_manifest_saved"],
            ),
            DepartmentSpec(
                department_id="data-science",
                name="Data Science",
                pillar="DATA SCIENCE",
                specializations=[
                    "Data Analysis", "Exploratory Data Analysis", "Statistical Analysis",
                    "Predictive Analytics", "Data Visualization", "Hypothesis Testing",
                    "Experimental Design", "Feature Analysis", "Data Storytelling", "Research Analytics",
                ],
                skills=["data-engineering", "testing-verification"],
                agents=["data-science-agent"],
                tools=["data-science-engine", "python", "pandas", "numpy"],
                dependencies=["data-engineering"],
                evaluation_criteria=["stats_validated_against_source_data"],
            ),
            DepartmentSpec(
                department_id="data-engineering",
                name="Data Engineering",
                pillar="DATA ENGINEERING",
                specializations=[
                    "Data Pipeline Engineering", "ETL / ELT", "Data Warehousing",
                    "Data Lakes", "Lakehouse Architecture", "Batch Processing",
                    "Stream Processing", "Data Modeling", "Data Integration",
                    "Data Governance", "Data Quality", "Data Observability",
                ],
                skills=["data-engineering", "database-engineering"],
                agents=["data-engineering-agent", "database-agent"],
                tools=["data-engineering-engine", "sqlite", "jsonl"],
                dependencies=["software-engineering"],
                evaluation_criteria=["data_quality_checks_pass", "lineage_recorded"],
            ),
            DepartmentSpec(
                department_id="mlops-engineering",
                name="MLOps Engineering",
                pillar="MLOPS ENGINEERING",
                specializations=[
                    "Experiment Tracking", "Model Registry", "Model Versioning",
                    "Training Pipelines", "Model Serving", "Model Deployment",
                    "Model Monitoring", "Drift Detection", "Model Retraining",
                    "ML CI/CD", "Reproducibility",
                ],
                skills=["devops-engineering", "ai-engineering"],
                agents=["mlops-agent", "devops-release-agent"],
                tools=["mlops-engine", "mlflow", "pytest"],
                dependencies=["machine-learning-engineering", "infrastructure-engineering"],
                evaluation_criteria=["drift_monitor_active", "model_version_registered"],
            ),
            DepartmentSpec(
                department_id="infrastructure-engineering",
                name="Infrastructure Engineering",
                pillar="INFRASTRUCTURE ENGINEERING",
                specializations=[
                    "Cloud Engineering", "DevOps", "Platform Engineering",
                    "Containerization", "Kubernetes", "CI/CD",
                    "Infrastructure as Code", "Monitoring", "Reliability Engineering",
                ],
                skills=["cloud-engineering", "devops-engineering", "reliability-engineering", "observability-engineering"],
                agents=["devops-release-agent", "performance-reliability-agent"],
                tools=["git", "docker", "github-actions"],
                dependencies=["software-engineering"],
                evaluation_criteria=["ci_checks_pass", "health_probe_pass"],
            ),
            DepartmentSpec(
                department_id="research-engineering",
                name="Research Engineering",
                pillar="RESEARCH ENGINEERING",
                specializations=[
                    "Research Methodology", "Literature Analysis", "Paper Implementation",
                    "Experiment Reproduction", "Benchmarking", "Technical Documentation", "Scientific Computing",
                ],
                skills=["reverse-engineering", "testing-verification"],
                agents=["research-engineering-agent"],
                tools=["research-adapters", "pytest"],
                dependencies=["software-engineering", "data-science"],
                evaluation_criteria=["experiment_reproducible", "benchmark_recorded"],
            ),
        ]
        for s in specs:
            self.register(s)
