"""Logging Configuration & Management.

Provides idempotent initialization, namespace isolation (under 'openclone'),
handler security, and host application logger preservation.
"""
from __future__ import annotations

import logging
import sys
from typing import Optional, TextIO

from openclone.logging.filters import SecretRedactionFilter
from openclone.logging.formatters import DevelopmentFormatter, StructuredJsonFormatter

_LOGGING_INITIALIZED: bool = False
_OPENCLONE_ROOT_LOGGER: str = "openclone"


def setup_logging(
    level: str | int = logging.INFO,
    format_type: str = "json",  # "json" or "development"
    destination: Optional[TextIO] = None,
    capture_root: bool = False,
    force_reconfigure: bool = False,
) -> logging.Logger:
    """Configures centralized logging for OpenClone without clobbering host environments.

    Guarantees:
    1. Idempotent: repeated calls do not duplicate handlers or messages.
    2. Namespace-isolated: configures 'openclone' hierarchy without clobbering root.
    3. Host-safe: pre-existing root handlers (e.g. VS Code, pytest) are untouched.
    4. Secure: SecretRedactionFilter and RedactingFormatter attached to all handlers.
    """
    global _LOGGING_INITIALIZED

    logger = logging.getLogger(_OPENCLONE_ROOT_LOGGER)
    if _LOGGING_INITIALIZED and not force_reconfigure:
        return logger

    # Resolve log level
    if isinstance(level, str):
        resolved_level = getattr(logging, level.upper(), logging.INFO)
    else:
        resolved_level = level

    logger.setLevel(resolved_level)

    # Remove only OpenClone-tagged handlers to prevent duplication if reconfigured
    for handler in list(logger.handlers):
        if getattr(handler, "_is_openclone_handler", False):
            logger.removeHandler(handler)

    # Build output stream handler
    target_dest = destination if destination is not None else sys.stderr
    stream_handler = logging.StreamHandler(target_dest)
    stream_handler._is_openclone_handler = True
    stream_handler.setLevel(resolved_level)

    # Attach secret redaction filter directly to handler
    stream_handler.addFilter(SecretRedactionFilter())

    # Attach formatter with traceback redaction
    if format_type == "development":
        stream_handler.setFormatter(DevelopmentFormatter())
    else:
        stream_handler.setFormatter(StructuredJsonFormatter())

    logger.addHandler(stream_handler)

    # Prevent bubbling up to root by default, ensuring host logger isn't polluted
    logger.propagate = capture_root

    # Explicit opt-in for root capture
    if capture_root:
        root_logger = logging.getLogger()
        # Ensure root has at least our handler if it has none, or attach tagged handler
        has_openclone_root_handler = any(getattr(h, "_is_openclone_handler", False) for h in root_logger.handlers)
        if not has_openclone_root_handler:
            root_stream = logging.StreamHandler(target_dest)
            root_stream._is_openclone_handler = True
            root_stream.setLevel(resolved_level)
            root_stream.addFilter(SecretRedactionFilter())
            root_stream.setFormatter(stream_handler.formatter)
            root_logger.addHandler(root_stream)

    _LOGGING_INITIALIZED = True
    return logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Get a namespaced OpenClone logger."""
    if not name or name == _OPENCLONE_ROOT_LOGGER:
        return logging.getLogger(_OPENCLONE_ROOT_LOGGER)
    if name.startswith(f"{_OPENCLONE_ROOT_LOGGER}."):
        return logging.getLogger(name)
    return logging.getLogger(f"{_OPENCLONE_ROOT_LOGGER}.{name}")
