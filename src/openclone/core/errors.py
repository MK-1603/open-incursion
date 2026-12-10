"""OpenClone Core Error Management & Taxonomy.

Centralized exception hierarchy, error codes, categories, and secure serialization
for OpenClone engineering runtime.
Zero external dependencies: uses Python standard library.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Dict, Optional


class ErrorCategory(str, Enum):
    """Standardized error categories across OpenClone platform."""
    SYSTEM = "SYSTEM"
    CONFIGURATION = "CONFIGURATION"
    SECURITY = "SECURITY"
    WORKFORCE = "WORKFORCE"
    AGENT = "AGENT"
    MODEL = "MODEL"
    PROVIDER = "PROVIDER"
    VALIDATION = "VALIDATION"
    SCHEMA = "SCHEMA"
    COMPLIANCE = "COMPLIANCE"
    INTEGRATION = "INTEGRATION"
    INTERNAL = "INTERNAL"


class ErrorCode(str, Enum):
    """Documented, stable error code registry."""
    # System & Runtime
    ERR_SYS_GENERAL = "ERR-SYS-001"
    ERR_SYS_CONFIG = "ERR-SYS-002"
    
    # Security
    ERR_SEC_BOUNDARY = "ERR-SEC-001"
    ERR_SEC_FIREWALL = "ERR-SEC-002"
    ERR_SEC_AGENT = "ERR-SEC-003"
    ERR_SEC_DATABASE = "ERR-SEC-004"
    ERR_SEC_SSRF = "ERR-SEC-005"
    ERR_SEC_LEDGER_TAMPER = "ERR-SEC-006"
    ERR_SEC_WAF = "ERR-SEC-007"
    ERR_SEC_ENV = "ERR-SEC-008"
    ERR_SEC_MEMORY = "ERR-SEC-009"
    
    # Validation & Schema
    ERR_VAL_SCHEMA = "ERR-VAL-001"
    
    # Model & Provider (MIE)
    ERR_MIE_GENERAL = "ERR-MIE-001"
    ERR_MIE_RATE_LIMIT = "ERR-MIE-002"
    ERR_MIE_TIMEOUT = "ERR-MIE-003"
    ERR_MIE_AUTH = "ERR-MIE-004"
    ERR_MIE_CIRCUIT_BREAKER = "ERR-MIE-005"
    
    # Workforce
    ERR_WRK_GENERAL = "ERR-WRK-001"
    ERR_WRK_DEPENDENCY = "ERR-WRK-002"

    # Loop Engineering
    ERR_LOOP_FAILED = "ERR-LOOP-001"
    ERR_LOOP_BUDGET = "ERR-LOOP-002"
    ERR_LOOP_TIMEOUT = "ERR-LOOP-003"
    ERR_LOOP_REPAIR = "ERR-LOOP-004"

    # Harness Engineering
    ERR_HARNESS_ISOLATION = "ERR-HRN-001"
    ERR_HARNESS_POLICY = "ERR-HRN-002"
    ERR_HARNESS_RECOVERY = "ERR-HRN-003"

    # Reverse Engineering
    ERR_REV_PERMISSION = "ERR-REV-001"
    ERR_REV_ANALYSIS = "ERR-REV-002"


class OpenCloneError(Exception):
    """Canonical base exception for all OpenClone operations."""
    default_code: str = ErrorCode.ERR_SYS_GENERAL.value
    default_category: str = ErrorCategory.SYSTEM.value
    default_status: int = 500

    def __init__(
        self,
        message: str,
        code: Optional[str] = None,
        category: Optional[str] = None,
        safe_message: Optional[str] = None,
        diagnostic_details: Optional[Dict[str, Any]] = None,
        http_status: Optional[int] = None,
        cause: Optional[BaseException] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or self.default_code
        self.category = category or self.default_category
        self.safe_message = safe_message or message
        self.diagnostic_details = diagnostic_details or {}
        self.http_status = http_status or self.default_status
        self.cause = cause
        if cause is not None:
            self.__cause__ = cause

        # Late import to prevent circular dependencies
        try:
            from openclone.logging.context import get_correlation_id, get_request_id
            self.correlation_id = get_correlation_id()
            self.request_id = get_request_id()
        except ImportError:
            self.correlation_id = "none"
            self.request_id = "none"

    def to_public_dict(self) -> Dict[str, Any]:
        """Safe user-facing serialization for MCP responses, webviews, and public APIs.
        Guarantees that no internal paths, credentials, or diagnostic secrets leak.
        Uses a strict allowlist.
        """
        try:
            from openclone.logging.redaction import redact
            clean_msg = redact(self.safe_message)
        except ImportError:
            clean_msg = self.safe_message

        return {
            "error": self.__class__.__name__,
            "code": self.code,
            "category": self.category,
            "message": clean_msg,
            "correlation_id": self.correlation_id,
            "request_id": self.request_id,
        }

    def to_diagnostic_dict(self) -> Dict[str, Any]:
        """Internal diagnostic serialization for secure local logs and audit ledgers only.
        Applies recursive data sanitization to diagnostic details and captures cause representation safely.
        Must NOT be returned directly across public MCP or webview responses.
        """
        try:
            from openclone.logging.redaction import redact, sanitize_data
            clean_details = sanitize_data(self.diagnostic_details)
            clean_internal_msg = redact(self.message)
            clean_cause = redact(repr(self.cause)) if self.cause is not None else None
        except ImportError:
            clean_details = self.diagnostic_details
            clean_internal_msg = self.message
            clean_cause = repr(self.cause) if self.cause is not None else None

        return {
            **self.to_public_dict(),
            "internal_message": clean_internal_msg,
            "diagnostic_details": clean_details,
            "cause": clean_cause,
            "exception_type": self.__class__.__name__,
        }


class OpenCloneRuntimeError(OpenCloneError):
    """Runtime execution errors within OpenClone platform."""
    default_code: str = ErrorCode.ERR_SYS_GENERAL.value
    default_category: str = ErrorCategory.SYSTEM.value
    default_status: int = 500


class OpenCloneSecurityError(OpenCloneError):
    """Base class for security, sandbox, policy, and firewall violations."""
    default_code: str = ErrorCode.ERR_SEC_BOUNDARY.value
    default_category: str = ErrorCategory.SECURITY.value
    default_status: int = 403


class OpenCloneValidationError(OpenCloneError):
    """Base class for schema, parameter, and payload validation failures."""
    default_code: str = ErrorCode.ERR_VAL_SCHEMA.value
    default_category: str = ErrorCategory.VALIDATION.value
    default_status: int = 400


class OpenCloneProviderError(OpenCloneError):
    """Base class for Model Interaction Engine (MIE) and external provider errors."""
    default_code: str = ErrorCode.ERR_MIE_GENERAL.value
    default_category: str = ErrorCategory.PROVIDER.value
    default_status: int = 502


class OpenCloneLoopError(OpenCloneRuntimeError):
    """Base error for Loop Engineering execution, repair, or verification failures."""
    default_code: str = ErrorCode.ERR_LOOP_FAILED.value
    default_category: str = ErrorCategory.SYSTEM.value
    default_status: int = 500


class OpenCloneBudgetExceededError(OpenCloneLoopError):
    """Raised when loop iteration, token, tool-call, or time budgets are exhausted."""
    default_code: str = ErrorCode.ERR_LOOP_BUDGET.value
    default_category: str = ErrorCategory.COMPLIANCE.value
    default_status: int = 429


class OpenCloneHarnessError(OpenCloneSecurityError):
    """Raised on harness sandbox, policy, or execution recovery violations."""
    default_code: str = ErrorCode.ERR_HARNESS_ISOLATION.value
    default_category: str = ErrorCategory.SECURITY.value
    default_status: int = 403


class OpenCloneReverseEngineeringError(OpenCloneError):
    """Raised on unauthorized or failed repository reverse-engineering inspections."""
    default_code: str = ErrorCode.ERR_REV_ANALYSIS.value
    default_category: str = ErrorCategory.SYSTEM.value
    default_status: int = 400
