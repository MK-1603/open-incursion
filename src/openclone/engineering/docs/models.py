"""Domain models for OpenClone Documentation Intelligence."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class CanonicalDocType(str, Enum):
    """The canonical architectural documents in OpenClone."""
    PRD = "PRD.md"
    TRD = "TRD.md"
    DESIGN = "DESIGN.md"
    ARCHITECTURE = "ARCHITECTURE.md"
    DATABASE = "DATABASE.md"
    API = "API.md"
    AGENTS = "AGENTS.md"


class DriftSeverity(str, Enum):
    """Severity of detected documentation drift."""
    INFO = "INFO"
    WARNING = "WARNING"
    BLOCKER = "BLOCKER"


@dataclass
class DocValidationResult:
    """Outcome of validating a canonical document."""
    doc_type: CanonicalDocType
    file_path: Path
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    extracted_metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "doc_type": self.doc_type.value,
            "file_path": str(self.file_path),
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "metadata_keys": list(self.extracted_metadata.keys()),
        }


@dataclass
class RequirementTrace:
    """Traceability mapping for a single requirement."""
    req_id: str
    title: str
    source_doc: str
    priority: str
    acceptance_criteria: List[str] = field(default_factory=list)
    implementation_files: List[str] = field(default_factory=list)
    test_functions: List[str] = field(default_factory=list)
    is_implemented: bool = False
    is_tested: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "req_id": self.req_id,
            "title": self.title,
            "source_doc": self.source_doc,
            "priority": self.priority,
            "acceptance_criteria_count": len(self.acceptance_criteria),
            "implementation_files": self.implementation_files,
            "test_functions": self.test_functions,
            "is_implemented": self.is_implemented,
            "is_tested": self.is_tested,
        }


@dataclass
class DriftReport:
    """Report of drift detected between code/implementation and architecture documentation."""
    doc_type: CanonicalDocType
    drift_type: str
    expected: Any
    actual: Any
    severity: DriftSeverity
    suggested_fix: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "doc_type": self.doc_type.value,
            "drift_type": self.drift_type,
            "expected": str(self.expected),
            "actual": str(self.actual),
            "severity": self.severity.value,
            "suggested_fix": self.suggested_fix,
        }
