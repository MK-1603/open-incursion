"""OpenClone Logging Subsystem.

Zero external dependencies: uses Python standard library.
Provides structured JSON logging, development formatting, secret redaction,
and context propagation across asynchronous tasks, threads, and MCP endpoints.
"""
from __future__ import annotations

import logging
from typing import Any

from openclone.logging.config import get_logger, setup_logging
from openclone.logging.context import (
    child_execution_context,
    get_correlation_id,
    get_mcp_request_id,
    get_parent_span_id,
    get_request_id,
    get_worker_id,
    root_execution_context,
    run_in_executor_with_context,
)
from openclone.logging.redaction import redact, sanitize_data

__all__ = [
    "setup_logging",
    "get_logger",
    "redact",
    "sanitize_data",
    "root_execution_context",
    "child_execution_context",
    "run_in_executor_with_context",
    "get_correlation_id",
    "get_request_id",
    "get_mcp_request_id",
    "get_worker_id",
    "get_parent_span_id",
]
