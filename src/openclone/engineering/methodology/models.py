"""Domain models and contracts for OpenClone 20 Engineering Methodologies."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class MethodologyCategory(str, Enum):
    """The 4 lifecycle categories established in OpenClone EIS."""
    FOUNDATION = "FOUNDATION"
    DEVELOPMENT = "DEVELOPMENT"
    QUALITY = "QUALITY"
    OPERATIONS = "OPERATIONS"


class ApplicationArchetype(str, Enum):
    """Application sizing and domain typology."""
    MINI = "MINI"          # Lightweight tool, CLI, micro-service, MVP
    BIG = "BIG"            # Full-scale enterprise SaaS, distributed cloud platform
    MOBILE = "MOBILE"      # iOS, Android, Flutter, React Native, mobile UX
    AI = "AI"              # AI-native, agent swarms, LLM pipelines, RAG


class MethodologyId(str, Enum):
    """The 20 canonical software engineering methodologies."""
    # A. Product & Design Foundation
    PRD_CREATION = "PRD_CREATION"
    DESIGN_SPEC = "DESIGN_SPEC"
    
    # B. Technical Architecture Foundation
    ARCHITECTURE_DESIGN = "ARCHITECTURE_DESIGN"
    DATABASE_DESIGN = "DATABASE_DESIGN"
    API_SPEC = "API_SPEC"
    AGENTS_SPEC = "AGENTS_SPEC"
    
    # C. Project Construction & Development
    IMPLEMENTATION_PLANNING = "IMPLEMENTATION_PLANNING"
    PROJECT_SETUP = "PROJECT_SETUP"
    FEATURE_DEVELOPMENT = "FEATURE_DEVELOPMENT"
    DATABASE_BACKEND_CONNECTION = "DATABASE_BACKEND_CONNECTION"
    AUTH_AUTHORIZATION = "AUTH_AUTHORIZATION"
    
    # D. Integrations & Engineering Quality
    MCP_CONNECTION = "MCP_CONNECTION"
    EXTERNAL_API_INTEGRATION = "EXTERNAL_API_INTEGRATION"
    TESTING_QA = "TESTING_QA"
    DEBUGGING_RCA = "DEBUGGING_RCA"
    SECURITY_AUDIT = "SECURITY_AUDIT"
    CODE_REVIEW_REFACTORING = "CODE_REVIEW_REFACTORING"
    
    # E. Production Operations
    DEPLOYMENT_SETUP = "DEPLOYMENT_SETUP"
    PRODUCTION_MONITORING = "PRODUCTION_MONITORING"
    
    # F. Release Governance
    FINAL_PRODUCTION_AUDIT = "FINAL_PRODUCTION_AUDIT"


@dataclass
class MethodologyContext:
    """Execution context provided to an engineering methodology."""
    project_name: str
    workspace_root: Path
    description: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    active_agent: str = "orchestrator"
    existing_documents: Dict[str, Path] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MethodologyResult:
    """Standardized result emitted by any engineering methodology execution."""
    methodology_id: MethodologyId
    category: MethodologyCategory
    success: bool
    status: str
    summary: str
    generated_files: List[Path] = field(default_factory=list)
    artifacts: Dict[str, Any] = field(default_factory=dict)
    metrics: Dict[str, Any] = field(default_factory=dict)
    evidence: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    next_recommended_phases: List[MethodologyId] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "methodology_id": self.methodology_id.value,
            "category": self.category.value,
            "success": self.success,
            "status": self.status,
            "summary": self.summary,
            "generated_files": [str(f) for f in self.generated_files],
            "artifacts_keys": list(self.artifacts.keys()),
            "metrics": self.metrics,
            "evidence": self.evidence,
            "errors": self.errors,
            "warnings": self.warnings,
            "next_recommended_phases": [p.value for p in self.next_recommended_phases],
        }


class BaseMethodology(ABC):
    """Abstract Base Class for all 20 OpenClone Engineering Methodologies."""

    @property
    @abstractmethod
    def methodology_id(self) -> MethodologyId:
        """Unique methodology identifier."""
        pass

    @property
    @abstractmethod
    def category(self) -> MethodologyCategory:
        """Lifecycle category."""
        pass

    @property
    @abstractmethod
    def primary_agent(self) -> str:
        """Primary owning specialist agent."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Brief summary of the engineering capability."""
        pass

    @abstractmethod
    def execute(self, context: MethodologyContext) -> MethodologyResult:
        """Execute the methodology logic against the provided project context."""
        pass


def infer_archetype(context: MethodologyContext) -> ApplicationArchetype:
    """Infer application sizing and domain archetype from context parameters, project name, or description."""
    explicit = context.parameters.get("app_type") or context.parameters.get("archetype")
    if explicit:
        try:
            return ApplicationArchetype(str(explicit).upper())
        except ValueError:
            pass

    text = f"{context.project_name} {context.description}".lower()
    if any(k in text for k in ["ai", "agent", "llm", "rag", "gpt", "model", "prompt", "swarm", "neural"]):
        return ApplicationArchetype.AI
    if any(k in text for k in ["mobile", "ios", "android", "flutter", "react native", "react-native", "phone", "tablet"]):
        return ApplicationArchetype.MOBILE
    if any(k in text for k in ["mini", "micro", "cli", "script", "tool", "utility", "mvp", "starter", "simple"]):
        return ApplicationArchetype.MINI
    return ApplicationArchetype.BIG


def resolve_canonical_doc_path(context: MethodologyContext, filename: str) -> Path:
    """Resolve destination path for a canonical document, prioritizing docs/ folder while preventing duplicates."""
    # 1. Explicit override in existing_documents
    if filename in context.existing_documents:
        return context.existing_documents[filename]

    # 2. If existing file exists in docs/ or root, reuse it (prevents duplicates)
    docs_file = context.workspace_root / "docs" / filename
    root_file = context.workspace_root / filename
    if docs_file.is_file():
        return docs_file
    if root_file.is_file():
        return root_file

    # 3. If explicit doc_location is 'root', write to root
    if context.parameters.get("doc_location") == "root":
        return root_file

    # 4. Standard OpenClone EIS location: docs/ folder
    docs_dir = context.workspace_root / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    return docs_file
