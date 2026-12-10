"""Execution Context and Correlation Management.

Uses Python standard library contextvars to propagate correlation identifiers,
request identifiers, worker metadata, and parent span associations across
asynchronous tasks, threads, subagents, and MCP tool invocations.
"""
from __future__ import annotations

import contextvars
import uuid
from contextlib import contextmanager
from typing import Any, Callable, Generator, Optional

_CORRELATION_ID: contextvars.ContextVar[str] = contextvars.ContextVar("openclone_correlation_id", default="")
_REQUEST_ID: contextvars.ContextVar[str] = contextvars.ContextVar("openclone_request_id", default="")
_MCP_REQUEST_ID: contextvars.ContextVar[str] = contextvars.ContextVar("openclone_mcp_request_id", default="")
_WORKER_ID: contextvars.ContextVar[str] = contextvars.ContextVar("openclone_worker_id", default="")
_PARENT_SPAN_ID: contextvars.ContextVar[str] = contextvars.ContextVar("openclone_parent_span_id", default="")


def get_correlation_id() -> str:
    """Return the active correlation ID or 'none' if unset."""
    cid = _CORRELATION_ID.get()
    return cid if cid else "none"


def get_request_id() -> str:
    """Return the active internal request ID or 'none' if unset."""
    rid = _REQUEST_ID.get()
    return rid if rid else "none"


def get_mcp_request_id() -> str:
    """Return the external MCP request ID or 'none' if unset."""
    mid = _MCP_REQUEST_ID.get()
    return mid if mid else "none"


def get_worker_id() -> str:
    """Return the active worker ID or 'none' if unset."""
    wid = _WORKER_ID.get()
    return wid if wid else "none"


def get_parent_span_id() -> str:
    """Return the parent span identifier or 'none' if unset."""
    pid = _PARENT_SPAN_ID.get()
    return pid if pid else "none"


@contextmanager
def root_execution_context(
    correlation_id: Optional[str] = None,
    request_id: Optional[str] = None,
    mcp_request_id: Optional[str] = None,
    worker_id: Optional[str] = None,
) -> Generator[str, None, None]:
    """Root execution boundary (e.g. incoming MCP request or CLI task start).
    Generates a new trusted correlation ID and request ID, storing external MCP request ID separately.
    Cleans up cleanly via token-based reset in finally block.
    """
    cid_val = correlation_id or f"corr_{uuid.uuid4().hex[:12]}"
    rid_val = request_id or f"req_{uuid.uuid4().hex[:8]}"
    mid_val = str(mcp_request_id) if mcp_request_id is not None else ""
    wid_val = worker_id or ""

    t_cid = _CORRELATION_ID.set(cid_val)
    t_rid = _REQUEST_ID.set(rid_val)
    t_mid = _MCP_REQUEST_ID.set(mid_val)
    t_wid = _WORKER_ID.set(wid_val)
    t_pid = _PARENT_SPAN_ID.set("")
    try:
        yield cid_val
    finally:
        _CORRELATION_ID.reset(t_cid)
        _REQUEST_ID.reset(t_rid)
        _MCP_REQUEST_ID.reset(t_mid)
        _WORKER_ID.reset(t_wid)
        _PARENT_SPAN_ID.reset(t_pid)


@contextmanager
def child_execution_context(
    worker_id: Optional[str] = None,
    task_id: Optional[str] = None,
) -> Generator[str, None, None]:
    """Child execution boundary (e.g. subagent invocation, task delegation, tool execution).
    Preserves parent correlation ID, sets parent_span_id to the parent request_id,
    and mints a fresh child request ID.
    """
    parent_cid = _CORRELATION_ID.get()
    if not parent_cid:
        parent_cid = f"corr_{uuid.uuid4().hex[:12]}"

    parent_rid = _REQUEST_ID.get()
    child_rid = f"req_child_{uuid.uuid4().hex[:8]}"
    effective_worker = worker_id or _WORKER_ID.get()

    t_cid = _CORRELATION_ID.set(parent_cid)
    t_rid = _REQUEST_ID.set(child_rid)
    t_pid = _PARENT_SPAN_ID.set(parent_rid)
    t_wid = _WORKER_ID.set(effective_worker)
    try:
        yield child_rid
    finally:
        _CORRELATION_ID.reset(t_cid)
        _REQUEST_ID.reset(t_rid)
        _PARENT_SPAN_ID.reset(t_pid)
        _WORKER_ID.reset(t_wid)


def run_in_executor_with_context(
    executor: Any,
    func: Callable[..., Any],
    *args: Any,
    **kwargs: Any
) -> Any:
    """Takes a fresh contextvars snapshot at the submission boundary and executes func
    in the worker thread under that exact context.
    Prevents context loss or cross-task pollution in thread pools.
    """
    ctx = contextvars.copy_context()
    return executor.submit(ctx.run, func, *args, **kwargs)
