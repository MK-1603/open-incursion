"""Intelligent root-cause failure classification for Loop Engineering."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Dict

from src.openclone.loop.retry_policy import FailureCategory


@dataclass
class FailureDiagnosis:
    """Structured failure diagnosis with strategy and security flags."""
    category: FailureCategory
    signature: str
    root_cause: str
    suggested_strategy: str
    requires_human_approval: bool = False

    def to_dict(self) -> Dict[str, object]:
        return {
            "category": self.category.value,
            "signature": self.signature,
            "root_cause": self.root_cause,
            "suggested_strategy": self.suggested_strategy,
            "requires_human_approval": self.requires_human_approval,
        }


class FailureAnalyzer:
    """Classifies execution/test failures deterministically into actionable root causes."""

    @classmethod
    def classify(cls, output: str, exit_code: int = 1) -> FailureDiagnosis:
        text = (output or "").strip()
        lower = text.lower()
        signature = hashlib.sha256(f"{exit_code}:{text[:400]}".encode("utf-8")).hexdigest()[:16]

        if any(tok in lower for tok in ("permissionerror", "security violation", "access denied", "unauthorized", "secret", "firewall", "escapes workspace")):
            return FailureDiagnosis(
                category=FailureCategory.SECURITY_FAILURE,
                signature=signature,
                root_cause="Security policy or permission boundary violation detected.",
                suggested_strategy="halt_and_escalate",
                requires_human_approval=True,
            )
        if any(tok in lower for tok in ("timeoutexpired", "timed out", "timeout")):
            return FailureDiagnosis(
                category=FailureCategory.TIMEOUT,
                signature=signature,
                root_cause="Subprocess or operation exceeded execution deadline.",
                suggested_strategy="optimize_or_split_workload",
            )
        if any(tok in lower for tok in ("syntaxerror", "indentationerror", "taberror")):
            return FailureDiagnosis(
                category=FailureCategory.SYNTAX_ERROR,
                signature=signature,
                root_cause="Invalid language syntax prevented parsing or compilation.",
                suggested_strategy="ast_syntax_repair",
            )
        if any(tok in lower for tok in ("importerror", "modulenotfounderror", "cannot import name")):
            return FailureDiagnosis(
                category=FailureCategory.IMPORT_FAILURE,
                signature=signature,
                root_cause="Missing module, unresolved import path, or circular import.",
                suggested_strategy="fix_import_or_dependency",
            )
        if any(tok in lower for tok in ("mypy", "typeerror", "ts23", "type mismatch")):
            return FailureDiagnosis(
                category=FailureCategory.TYPE_ERROR,
                signature=signature,
                root_cause="Static or runtime type contract mismatch.",
                suggested_strategy="align_type_signatures",
            )
        if any(tok in lower for tok in ("ruff", "flake8", "eslint", "lint error", "pylint")):
            return FailureDiagnosis(
                category=FailureCategory.LINT_ERROR,
                signature=signature,
                root_cause="Code style or static linter rule violation.",
                suggested_strategy="apply_lint_fix",
            )
        if any(tok in lower for tok in ("npm err", "tsc", "webpack", "vite build", "build failed", "compilation failed")):
            return FailureDiagnosis(
                category=FailureCategory.BUILD_FAILURE,
                signature=signature,
                root_cause="Application build or bundling failed.",
                suggested_strategy="repair_build_target",
            )
        if any(tok in lower for tok in ("connectionrefused", "econnrefused", "database error", "sqlite3", "http 5", "502", "503")):
            return FailureDiagnosis(
                category=FailureCategory.INTEGRATION_FAILURE,
                signature=signature,
                root_cause="External service, IPC, or database integration failure.",
                suggested_strategy="verify_service_contract",
            )
        if any(tok in lower for tok in ("missing env", "keyerror", "configuration", "pyproject", "yaml")):
            return FailureDiagnosis(
                category=FailureCategory.CONFIGURATION_FAILURE,
                signature=signature,
                root_cause="Missing or invalid configuration setting.",
                suggested_strategy="validate_configuration",
            )
        if any(tok in lower for tok in ("assertionerror", "failed", "pytest", "unittest", "e   assert")):
            return FailureDiagnosis(
                category=FailureCategory.TEST_FAILURE,
                signature=signature,
                root_cause="Automated test assertion or expectation failed.",
                suggested_strategy="repair_failing_logic",
            )
        if any(tok in lower for tok in ("traceback", "exception", "runtimeerror", "valueerror", "attributeerror")):
            return FailureDiagnosis(
                category=FailureCategory.RUNTIME_EXCEPTION,
                signature=signature,
                root_cause="Unhandled runtime exception occurred during execution.",
                suggested_strategy="add_guard_and_fix_logic",
            )
        return FailureDiagnosis(
            category=FailureCategory.UNKNOWN,
            signature=signature,
            root_cause=text[:200] if text else "Unclassified non-zero exit failure.",
            suggested_strategy="inspect_and_repair",
        )
