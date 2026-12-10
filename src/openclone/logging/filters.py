"""LogRecord Filtering Engine.

Intercepts log records before handlers emit them, ensuring messages, arguments,
and custom extra fields are deeply sanitized.
"""
from __future__ import annotations

import logging
from typing import Any

from openclone.logging.redaction import redact, sanitize_data

STANDARD_LOGRECORD_ATTRS = {
    "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
    "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
    "created", "msecs", "relativeCreated", "thread", "threadName",
    "processName", "process", "message", "asctime", "_is_openclone_handler"
}


class SecretRedactionFilter(logging.Filter):
    """Multi-pass sanitization filter attached directly to OpenClone handlers."""

    def filter(self, record: logging.LogRecord) -> bool:
        # 1. If record has formatting arguments, do NOT sanitize record.msg before formatting,
        # otherwise %s / %d specifiers might get broken. Only sanitize args.
        # If record has NO args, sanitize msg directly.
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(sanitize_data(a) for a in record.args)
            elif isinstance(record.args, dict):
                record.args = {k: sanitize_data(v) for k, v in record.args.items()}
        else:
            if isinstance(record.msg, str):
                record.msg = redact(record.msg)

        # 2. Sanitize pre-existing formatted exc_text if already rendered
        if record.exc_text:
            record.exc_text = redact(record.exc_text)

        # 3. Sanitize stack_info if present
        if record.stack_info:
            record.stack_info = redact(record.stack_info)

        # 4. Sanitize custom extra attributes attached to record
        for key, value in list(record.__dict__.items()):
            if key not in STANDARD_LOGRECORD_ATTRS and not key.startswith("_"):
                setattr(record, key, sanitize_data(value))

        return True
