"""Formatters for Structured JSON and Development Logging.

Includes RedactingFormatterBase to guarantee that exception tracebacks and stack
traces formatted during logging are scrubbed before reaching any output sink.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict

from openclone.logging.context import (
    get_correlation_id,
    get_mcp_request_id,
    get_parent_span_id,
    get_request_id,
    get_worker_id,
)
from openclone.logging.redaction import redact, sanitize_data


class RedactingFormatterBase(logging.Formatter):
    """Base formatter guaranteeing that formatted tracebacks and stack traces are scrubbed."""

    def formatException(self, ei: Any) -> str:
        raw_traceback = super().formatException(ei)
        return redact(raw_traceback)

    def formatStack(self, stack_info: str) -> str:
        raw_stack = super().formatStack(stack_info)
        return redact(raw_stack)


class StructuredJsonFormatter(RedactingFormatterBase):
    """Production-grade structured JSON log formatter with correlation metadata."""

    def format(self, record: logging.LogRecord) -> str:
        try:
            # Format message with scrubbed args
            formatted_message = record.getMessage()
            if isinstance(formatted_message, str):
                formatted_message = redact(formatted_message)
        except Exception:
            formatted_message = redact(str(record.msg))

        log_data: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": formatted_message,
            "correlation_id": getattr(record, "correlation_id", None) or get_correlation_id(),
            "request_id": getattr(record, "request_id", None) or get_request_id(),
            "worker_id": getattr(record, "worker_id", None) or get_worker_id(),
            "parent_span_id": getattr(record, "parent_span_id", None) or get_parent_span_id(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Include exception traceback if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        elif record.exc_text:
            log_data["exception"] = redact(record.exc_text)

        # Include stack info if present
        if record.stack_info:
            log_data["stack_info"] = self.formatStack(record.stack_info)

        # Include extra custom attributes
        standard_keys = {
            "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
            "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
            "created", "msecs", "relativeCreated", "thread", "threadName",
            "processName", "process", "message", "asctime", "_is_openclone_handler",
            "correlation_id", "request_id", "worker_id", "parent_span_id"
        }
        extras = {
            k: sanitize_data(v)
            for k, v in record.__dict__.items()
            if k not in standard_keys and not k.startswith("_")
        }
        if extras:
            log_data["extra"] = extras

        try:
            return json.dumps(log_data, default=lambda o: sanitize_data(repr(o)))
        except Exception as e:
            # Fallback fail-safe: never crash the logger or leak secrets
            return json.dumps({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "level": "ERROR",
                "logger": record.name,
                "message": f"[JSON_FORMATTER_FALLBACK_ERROR: {redact(str(e))}]",
                "original_message": redact(formatted_message[:200]),
            })


class DevelopmentFormatter(RedactingFormatterBase):
    """Readable human-friendly formatter for local development."""

    def __init__(self) -> None:
        super().__init__(
            fmt="%(asctime)s [%(levelname)s] [%(correlation_id)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

    def format(self, record: logging.LogRecord) -> str:
        if not hasattr(record, "correlation_id") or not record.correlation_id:
            record.correlation_id = get_correlation_id()
        formatted = super().format(record)
        return redact(formatted)
