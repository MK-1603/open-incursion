"""Loop Engineering retry policy, failure taxonomy, stages, and terminal states."""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Set


class LoopStage(str, enum.Enum):
    """Canonical Loop Engineering execution stages."""
    PLAN = "PLAN"
    EXECUTE = "EXECUTE"
    OBSERVE = "OBSERVE"
    TEST = "TEST"
    ANALYZE = "ANALYZE"
    REPAIR = "REPAIR"
    REVERIFY = "REVERIFY"
    COMPLETE = "COMPLETE"


class TerminalState(str, enum.Enum):
    """Explicit terminal outcomes for loop and autonomous executions."""
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    BLOCKED = "BLOCKED"
    CANCELLED = "CANCELLED"
    TIMEOUT = "TIMEOUT"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    NEEDS_APPROVAL = "NEEDS_APPROVAL"


class FailureCategory(str, enum.Enum):
    """Failure categories supported by intelligent loop diagnosis."""
    TEST_FAILURE = "test_failure"
    BUILD_FAILURE = "build_failure"
    IMPORT_FAILURE = "import_failure"
    TYPE_ERROR = "type_error"
    LINT_ERROR = "lint_error"
    RUNTIME_EXCEPTION = "runtime_exception"
    INTEGRATION_FAILURE = "integration_failure"
    SECURITY_FAILURE = "security_failure"
    CONFIGURATION_FAILURE = "configuration_failure"
    SYNTAX_ERROR = "syntax_error"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class RetryPolicy:
    """Deterministic retry and backoff constraints for bounded repair loops."""
    max_attempts: int = 3
    base_delay_seconds: float = 0.0
    backoff_multiplier: float = 2.0
    max_consecutive_identical_failures: int = 2
    halt_on_categories: Set[FailureCategory] = field(
        default_factory=lambda: {FailureCategory.SECURITY_FAILURE}
    )

    def can_retry(self, attempt: int, category: FailureCategory) -> bool:
        """Return True only when budget remains and failure category is safely retriable."""
        if category in self.halt_on_categories:
            return False
        return attempt < max(1, self.max_attempts)

    def delay_for_attempt(self, attempt: int) -> float:
        """Compute bounded backoff delay for a retry attempt."""
        if self.base_delay_seconds <= 0 or attempt <= 1:
            return 0.0
        return self.base_delay_seconds * (self.backoff_multiplier ** (attempt - 1))
