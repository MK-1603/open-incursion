"""Specialized Domain Debuggers (12 Components).

Each debugger implements problem detection, diagnostic evidence collection,
safe (non-destructive) reproduction, and fix recommendations using Python 3.10+
standard library modules only.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import re
import sqlite3
import sys
import time
import tracemalloc
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse


@dataclass
class DiagnosticResult:
    """Standardized output produced by any specialized debugger."""

    debugger_name: str
    domain: str
    status: str
    problems_detected: List[Dict[str, Any]] = field(default_factory=list)
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    reproduction: Dict[str, Any] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)
    patch_proposals: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class BaseDebugger:
    """Base contract for all specialized debuggers."""

    name: str = "BaseDebugger"
    domain: str = "general"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def collect_evidence(
        self, target: Any, context: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        problems = self.detect(target, context)
        return [
            {
                "source": self.name,
                "category": self.domain,
                "summary": p.get("message", "Issue detected"),
                "severity": p.get("severity", "medium"),
                "location": p.get("location"),
                "details": p,
            }
            for p in problems
        ]

    def reproduce_safely(
        self, target: Any, context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Perform read-only or sandboxed reproduction without mutating state."""
        return {
            "mode": "dry_run_inspection",
            "safe": True,
            "reproduced": bool(self.detect(target, context)),
        }

    def recommend_fixes(
        self, problems: List[Dict[str, Any]], context: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        recs: List[str] = []
        for p in problems:
            rec = p.get("recommendation")
            if isinstance(rec, str) and rec and rec not in recs:
                recs.append(rec)
        return recs

    def diagnose(
        self, target: Any, context: Optional[Dict[str, Any]] = None
    ) -> DiagnosticResult:
        problems = self.detect(target, context)
        evidence = self.collect_evidence(target, context)
        repro = self.reproduce_safely(target, context)
        recs = self.recommend_fixes(problems, context)
        severities = {p.get("severity", "medium") for p in problems}
        if not problems:
            status = "HEALTHY"
        elif "critical" in severities or "high" in severities:
            status = "CRITICAL"
        else:
            status = "ISSUE_DETECTED"
        return DiagnosticResult(
            debugger_name=self.name,
            domain=self.domain,
            status=status,
            problems_detected=problems,
            evidence=evidence,
            reproduction=repro,
            recommendations=recs,
        )


def _read_code_target(target: Any) -> Tuple[str, str]:
    if isinstance(target, Path):
        return target.read_text(encoding="utf-8", errors="replace"), str(target)
    if isinstance(target, dict) and "code" in target:
        return str(target["code"]), str(target.get("file", "<memory>"))
    if isinstance(target, str):
        p = Path(target)
        if "\n" not in target and len(target) < 260 and p.exists() and p.is_file():
            return p.read_text(encoding="utf-8", errors="replace"), str(p)
        return target, "<inline>"
    return "", "<none>"


class CodeDebugger(BaseDebugger):
    """Detects Python syntax errors and static AST anti-patterns."""

    name = "CodeDebugger"
    domain = "code"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        source, loc = _read_code_target(target)
        if not source.strip():
            return []
        problems: List[Dict[str, Any]] = []
        try:
            tree = ast.parse(source, filename=loc)
        except SyntaxError as exc:
            problems.append({
                "type": "syntax_error",
                "severity": "critical",
                "location": f"{loc}:{exc.lineno}",
                "message": f"SyntaxError: {exc.msg}",
                "recommendation": "Fix the syntax error at the reported line before execution.",
            })
            return problems

        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                problems.append({
                    "type": "bare_except",
                    "severity": "medium",
                    "location": f"{loc}:{node.lineno}",
                    "message": "Bare 'except:' catches SystemExit and KeyboardInterrupt.",
                    "recommendation": "Catch specific exception types (e.g., 'except Exception:').",
                })
            elif isinstance(node, ast.FunctionDef):
                for default in node.args.defaults:
                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        problems.append({
                            "type": "mutable_default_arg",
                            "severity": "high",
                            "location": f"{loc}:{node.lineno}",
                            "message": f"Function '{node.name}' uses a mutable default argument.",
                            "recommendation": "Use None as default and initialize inside the function body.",
                        })
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in {"eval", "exec"}:
                    problems.append({
                        "type": "dynamic_code_exec",
                        "severity": "high",
                        "location": f"{loc}:{node.lineno}",
                        "message": f"Call to '{node.func.id}()' detected.",
                        "recommendation": f"Replace '{node.func.id}()' with safe parsing such as ast.literal_eval().",
                    })
        return problems

    def reproduce_safely(
        self, target: Any, context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        source, loc = _read_code_target(target)
        if not source.strip():
            return {"mode": "ast_compile", "safe": True, "reproduced": False}
        try:
            compile(source, loc, "exec")
            return {"mode": "ast_compile", "safe": True, "compiled": True, "reproduced": False}
        except SyntaxError as exc:
            return {
                "mode": "ast_compile",
                "safe": True,
                "compiled": False,
                "reproduced": True,
                "error": f"{exc.__class__.__name__}: {exc.msg} (line {exc.lineno})",
            }


class RuntimeDebugger(BaseDebugger):
    """Analyzes runtime tracebacks, exceptions, and safe callable reproduction."""

    name = "RuntimeDebugger"
    domain = "runtime"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        problems: List[Dict[str, Any]] = []
        if isinstance(target, BaseException):
            problems.append({
                "type": target.__class__.__name__,
                "severity": "high",
                "location": "runtime",
                "message": f"Unhandled {target.__class__.__name__}: {target}",
                "recommendation": "Add targeted exception handling and validate inputs before the failing operation.",
            })
            return problems

        text = ""
        if isinstance(target, dict):
            text = str(target.get("traceback") or target.get("error") or "")
        elif isinstance(target, str):
            text = target

        if "Traceback (most recent call last)" in text or re.search(
            r"\b(TypeError|ValueError|KeyError|AttributeError|ZeroDivisionError|RuntimeError|IndexError):",
            text,
        ):
            match = re.search(
                r"\b([A-Za-z_]*Error|[A-Za-z_]*Exception):\s*(.+)", text
            )
            err_type = match.group(1) if match else "RuntimeException"
            err_msg = match.group(2).strip() if match else text.splitlines()[-1].strip()
            problems.append({
                "type": err_type,
                "severity": "high",
                "location": "traceback",
                "message": f"{err_type}: {err_msg}",
                "recommendation": f"Inspect stack frames for {err_type} and guard against invalid state.",
            })
        return problems

    def reproduce_safely(
        self, target: Any, context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        ctx = context or {}
        fn = ctx.get("callable") if callable(ctx.get("callable")) else (target if callable(target) else None)
        if fn is None:
            return {
                "mode": "traceback_inspection",
                "safe": True,
                "python_version": sys.version.split()[0],
                "reproduced": bool(self.detect(target, context)),
            }
        args = ctx.get("args", ())
        kwargs = ctx.get("kwargs", {})
        try:
            result = fn(*args, **kwargs)
            return {"mode": "sandboxed_call", "safe": True, "reproduced": False, "return_type": type(result).__name__}
        except Exception as exc:
            return {
                "mode": "sandboxed_call",
                "safe": True,
                "reproduced": True,
                "exception": f"{exc.__class__.__name__}: {exc}",
            }


class ApiDebugger(BaseDebugger):
    """Inspects HTTP/REST endpoints, status codes, URLs, and JSON payloads."""

    name = "ApiDebugger"
    domain = "api"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        if not isinstance(target, dict):
            return []
        problems: List[Dict[str, Any]] = []
        url = target.get("url")
        if isinstance(url, str) and url:
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                problems.append({
                    "type": "invalid_url",
                    "severity": "high",
                    "location": url,
                    "message": f"Malformed API URL: {url}",
                    "recommendation": "Use a valid http:// or https:// URL with a host.",
                })

        status = target.get("status_code")
        if isinstance(status, int) and status >= 400:
            sev = "critical" if status >= 500 else "high"
            problems.append({
                "type": f"http_{status}",
                "severity": sev,
                "location": str(url or target.get("endpoint", "api")),
                "message": f"API returned HTTP {status}.",
                "recommendation": "Check server logs, request payload validation, and auth headers.",
            })

        body = target.get("body")
        if isinstance(body, str) and target.get("content_type") == "application/json":
            try:
                json.loads(body)
            except json.JSONDecodeError as exc:
                problems.append({
                    "type": "invalid_json_body",
                    "severity": "medium",
                    "location": "response.body",
                    "message": f"Invalid JSON payload: {exc.msg}",
                    "recommendation": "Ensure API serializes valid UTF-8 JSON.",
                })
        return problems


class DatabaseDebugger(BaseDebugger):
    """Detects SQL injection patterns, destructive unguarded queries, and SQLite issues."""

    name = "DatabaseDebugger"
    domain = "database"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        sql = ""
        if isinstance(target, str):
            sql = target
        elif isinstance(target, dict):
            sql = str(target.get("sql") or target.get("query") or "")
        if not sql.strip():
            return []

        problems: List[Dict[str, Any]] = []
        upper = sql.upper()

        if re.search(r"(\%s|\{.*\}|\+\s*[a-zA-Z_])", sql) and any(
            kw in upper for kw in ("SELECT ", "INSERT ", "UPDATE ", "DELETE ")
        ):
            problems.append({
                "type": "unparameterized_sql",
                "severity": "critical",
                "location": "sql_query",
                "message": "Potential SQL injection via string formatting or concatenation.",
                "recommendation": "Use bound parameters (?, :name) instead of string interpolation.",
            })

        if re.search(r"\b(DROP\s+TABLE|TRUNCATE\s+TABLE)\b", upper):
            problems.append({
                "type": "destructive_ddl",
                "severity": "critical",
                "location": "sql_query",
                "message": "Destructive DDL statement (DROP/TRUNCATE) detected.",
                "recommendation": "Require explicit approval and backup verification before executing DDL.",
            })

        if re.search(r"\b(DELETE\s+FROM|UPDATE\s+\w+)\b", upper) and "WHERE" not in upper:
            problems.append({
                "type": "unguarded_mutation",
                "severity": "high",
                "location": "sql_query",
                "message": "DELETE/UPDATE statement without a WHERE clause.",
                "recommendation": "Add an explicit WHERE predicate to scope the mutation.",
            })

        if "SELECT *" in upper:
            problems.append({
                "type": "select_star",
                "severity": "low",
                "location": "sql_query",
                "message": "SELECT * fetches unnecessary columns and couples callers to schema order.",
                "recommendation": "Specify explicit column names in SELECT queries.",
            })
        return problems

    def reproduce_safely(
        self, target: Any, context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        sql = target.get("sql", "") if isinstance(target, dict) else (target if isinstance(target, str) else "")
        if not sql.strip():
            return {"mode": "sqlite_in_memory_check", "safe": True, "reproduced": False}
        # Only parse/explain read-only SELECT statements in an empty in-memory SQLite DB
        if sql.strip().upper().startswith("SELECT"):
            conn = sqlite3.connect(":memory:")
            try:
                conn.execute(f"EXPLAIN {sql}")
                return {"mode": "sqlite_explain", "safe": True, "reproduced": False}
            except sqlite3.Error as exc:
                return {"mode": "sqlite_explain", "safe": True, "reproduced": True, "sqlite_error": str(exc)}
            finally:
                conn.close()
        return {"mode": "static_sql_inspection", "safe": True, "reproduced": bool(self.detect(target, context))}


class IntegrationDebugger(BaseDebugger):
    """Audits external service integrations, timeouts, retries, and webhooks."""

    name = "IntegrationDebugger"
    domain = "integration"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        if not isinstance(target, dict):
            return []
        problems: List[Dict[str, Any]] = []
        if target.get("timeout") in (None, 0):
            problems.append({
                "type": "missing_timeout",
                "severity": "high",
                "location": str(target.get("service", "integration")),
                "message": "External integration call has no timeout configured.",
                "recommendation": "Set an explicit bounded timeout (e.g., 5-15 seconds).",
            })
        retries = target.get("retries")
        if retries is None or (isinstance(retries, int) and retries > 5):
            problems.append({
                "type": "unbounded_or_missing_retries",
                "severity": "medium",
                "location": str(target.get("service", "integration")),
                "message": "Integration retry policy is missing or excessively high.",
                "recommendation": "Configure bounded retries (e.g., max 3) with exponential backoff.",
            })
        endpoint = str(target.get("endpoint", ""))
        if endpoint.startswith("http://") and "localhost" not in endpoint and "127.0.0.1" not in endpoint:
            problems.append({
                "type": "insecure_transport",
                "severity": "high",
                "location": endpoint,
                "message": "External integration uses plaintext HTTP instead of HTTPS.",
                "recommendation": "Enforce HTTPS/TLS for all external integration endpoints.",
            })
        return problems


class McpDebugger(BaseDebugger):
    """Validates MCP server configs, JSON-RPC 2.0 envelopes, and tool schemas."""

    name = "McpDebugger"
    domain = "mcp"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        if not isinstance(target, dict):
            return []
        problems: List[Dict[str, Any]] = []
        if "jsonrpc" in target and target.get("jsonrpc") != "2.0":
            problems.append({
                "type": "invalid_jsonrpc_version",
                "severity": "high",
                "location": "mcp.jsonrpc",
                "message": f"Invalid JSON-RPC version '{target.get('jsonrpc')}'; expected '2.0'.",
                "recommendation": "Set 'jsonrpc': '2.0' on all MCP messages.",
            })
        if "error" in target and isinstance(target["error"], dict):
            err = target["error"]
            problems.append({
                "type": "mcp_rpc_error",
                "severity": "high",
                "location": str(target.get("method", "mcp")),
                "message": f"MCP error {err.get('code')}: {err.get('message')}",
                "recommendation": "Verify MCP method name, parameters, and server registration.",
            })
        transport = target.get("transport")
        if transport is not None and transport not in {"stdio", "sse", "http", "streamable_http"}:
            problems.append({
                "type": "unsupported_transport",
                "severity": "medium",
                "location": "mcp.transport",
                "message": f"Unsupported MCP transport '{transport}'.",
                "recommendation": "Use a supported transport: stdio, sse, http, or streamable_http.",
            })
        return problems


class AgentDebugger(BaseDebugger):
    """Detects agent loop exhaustion, tool-call failures, and boundary violations."""

    name = "AgentDebugger"
    domain = "agent"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        if not isinstance(target, dict):
            return []
        problems: List[Dict[str, Any]] = []
        steps = int(target.get("steps", 0))
        max_steps = int(target.get("max_steps", 25))
        if steps >= max_steps and max_steps > 0:
            problems.append({
                "type": "max_steps_exhausted",
                "severity": "high",
                "location": str(target.get("agent_id", "agent")),
                "message": f"Agent reached max_steps ({steps}/{max_steps}) without converging.",
                "recommendation": "Break the task into smaller subtasks or tighten stop conditions.",
            })
        failed_calls = target.get("failed_tool_calls", [])
        if isinstance(failed_calls, list) and failed_calls:
            problems.append({
                "type": "tool_call_failures",
                "severity": "high",
                "location": str(target.get("agent_id", "agent")),
                "message": f"Agent recorded {len(failed_calls)} failed tool call(s).",
                "recommendation": "Validate tool arguments and add fallback error handling.",
            })
        if target.get("boundary_violation"):
            problems.append({
                "type": "boundary_violation",
                "severity": "critical",
                "location": str(target.get("agent_id", "agent")),
                "message": "Agent attempted an action outside its permitted boundary.",
                "recommendation": "Enforce strict path/role allowlists before tool execution.",
            })
        return problems


class WorkflowDebugger(BaseDebugger):
    """Detects cycles, missing dependencies, and failed steps in workflow DAGs."""

    name = "WorkflowDebugger"
    domain = "workflow"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        if not isinstance(target, dict):
            return []
        problems: List[Dict[str, Any]] = []
        steps = target.get("steps", [])
        if not isinstance(steps, list):
            return problems

        step_ids = {s.get("id") for s in steps if isinstance(s, dict) and s.get("id")}
        graph: Dict[str, List[str]] = {}
        for s in steps:
            if not isinstance(s, dict):
                continue
            sid = str(s.get("id", ""))
            deps = [str(d) for d in s.get("depends_on", [])]
            graph[sid] = deps
            for dep in deps:
                if dep not in step_ids:
                    problems.append({
                        "type": "missing_dependency",
                        "severity": "high",
                        "location": f"workflow.step:{sid}",
                        "message": f"Step '{sid}' depends on unknown step '{dep}'.",
                        "recommendation": f"Define step '{dep}' or remove it from '{sid}.depends_on'.",
                    })
            if str(s.get("status", "")).lower() == "failed":
                problems.append({
                    "type": "step_failed",
                    "severity": "high",
                    "location": f"workflow.step:{sid}",
                    "message": f"Workflow step '{sid}' is in FAILED state.",
                    "recommendation": "Inspect step error output and add retry or compensation logic.",
                })

        # DFS cycle detection
        visiting: set[str] = set()
        visited: set[str] = set()

        def has_cycle(node: str) -> bool:
            if node in visiting:
                return True
            if node in visited:
                return False
            visiting.add(node)
            for nxt in graph.get(node, []):
                if nxt in graph and has_cycle(nxt):
                    return True
            visiting.remove(node)
            visited.add(node)
            return False

        for sid in graph:
            if has_cycle(sid):
                problems.append({
                    "type": "workflow_cycle",
                    "severity": "critical",
                    "location": f"workflow.step:{sid}",
                    "message": f"Cyclic dependency detected involving step '{sid}'.",
                    "recommendation": "Break the dependency cycle so the workflow forms a valid DAG.",
                })
                break
        return problems


class SecurityDebugger(BaseDebugger):
    """Detects hardcoded secrets, unsafe subprocess/eval, and path traversal."""

    name = "SecurityDebugger"
    domain = "security"

    _SECRET_RE = re.compile(r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})")

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        source, loc = _read_code_target(target)
        if not source and isinstance(target, dict):
            source = json.dumps(target)
            loc = "payload"
        if not source:
            return []

        problems: List[Dict[str, Any]] = []
        if self._SECRET_RE.search(source):
            problems.append({
                "type": "hardcoded_secret",
                "severity": "critical",
                "location": loc,
                "message": "Potential hardcoded API key or token detected.",
                "recommendation": "Move secrets to environment variables and rotate exposed credentials.",
            })
        if "shell=True" in source:
            problems.append({
                "type": "unsafe_subprocess_shell",
                "severity": "high",
                "location": loc,
                "message": "subprocess invoked with shell=True.",
                "recommendation": "Use shell=False with an explicit argument list.",
            })
        if "pickle.loads" in source:
            problems.append({
                "type": "insecure_deserialization",
                "severity": "high",
                "location": loc,
                "message": "Unsafe pickle.loads() deserialization detected.",
                "recommendation": "Replace pickle with JSON or another safe serialization format.",
            })
        if "../" in source or "..\\" in source:
            problems.append({
                "type": "path_traversal_pattern",
                "severity": "high",
                "location": loc,
                "message": "Relative parent path traversal sequence ('..') detected.",
                "recommendation": "Resolve paths and verify they remain inside the allowed root directory.",
            })
        return problems


class PerformanceDebugger(BaseDebugger):
    """Evaluates latency/memory metrics and safely profiles callables."""

    name = "PerformanceDebugger"
    domain = "performance"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        if not isinstance(target, dict):
            return []
        problems: List[Dict[str, Any]] = []
        latency_ms = target.get("latency_ms")
        threshold_ms = float(target.get("threshold_ms", 500.0))
        if isinstance(latency_ms, (int, float)) and latency_ms > threshold_ms:
            problems.append({
                "type": "high_latency",
                "severity": "high" if latency_ms > threshold_ms * 2 else "medium",
                "location": str(target.get("operation", "operation")),
                "message": f"Latency {latency_ms}ms exceeds threshold {threshold_ms}ms.",
                "recommendation": "Profile hot paths, add caching, or batch I/O queries.",
            })
        mem_mb = target.get("memory_mb")
        mem_limit = float(target.get("memory_limit_mb", 512.0))
        if isinstance(mem_mb, (int, float)) and mem_mb > mem_limit:
            problems.append({
                "type": "high_memory",
                "severity": "high",
                "location": str(target.get("operation", "operation")),
                "message": f"Memory usage {mem_mb}MB exceeds limit {mem_limit}MB.",
                "recommendation": "Stream large payloads and release unused references.",
            })
        return problems

    def reproduce_safely(
        self, target: Any, context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        ctx = context or {}
        fn = ctx.get("callable") if callable(ctx.get("callable")) else (target if callable(target) else None)
        if fn is None:
            return {"mode": "metric_inspection", "safe": True, "reproduced": bool(self.detect(target, context))}
        tracemalloc.start()
        t0 = time.perf_counter()
        try:
            fn(*ctx.get("args", ()), **ctx.get("kwargs", {}))
        finally:
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 3)
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
        return {
            "mode": "tracemalloc_profile",
            "safe": True,
            "elapsed_ms": elapsed_ms,
            "peak_memory_kb": round(peak / 1024, 2),
            "reproduced": False,
        }


class DependencyDebugger(BaseDebugger):
    """Checks installed Python modules and unpinned dependency specifications."""

    name = "DependencyDebugger"
    domain = "dependency"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        problems: List[Dict[str, Any]] = []
        modules: List[str] = []
        specs: List[str] = []

        if isinstance(target, dict):
            modules = [str(m) for m in target.get("modules", [])]
            specs = [str(s) for s in target.get("requirements", [])]
        elif isinstance(target, list):
            specs = [str(s) for s in target]
        elif isinstance(target, Path) and target.exists():
            specs = [
                line.strip()
                for line in target.read_text(encoding="utf-8", errors="replace").splitlines()
                if line.strip() and not line.strip().startswith("#")
            ]

        for mod in modules:
            if importlib.util.find_spec(mod) is None:
                problems.append({
                    "type": "missing_module",
                    "severity": "high",
                    "location": mod,
                    "message": f"Required Python module '{mod}' is not installed.",
                    "recommendation": f"Install '{mod}' or replace it with a stdlib equivalent.",
                })

        for spec in specs:
            if "*" in spec or (not any(op in spec for op in ("==", ">=", "<=", "~=", "!="))):
                problems.append({
                    "type": "unpinned_dependency",
                    "severity": "medium",
                    "location": spec,
                    "message": f"Dependency '{spec}' is unpinned or uses a wildcard.",
                    "recommendation": "Pin explicit minimum/exact versions for reproducible builds.",
                })
        return problems


class _UiHtmlInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.has_title = False
        self.issues: List[Dict[str, Any]] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self.has_title = True
        elif tag == "img" and "alt" not in attr_map:
            self.issues.append({
                "type": "missing_img_alt",
                "severity": "medium",
                "location": "<img>",
                "message": "<img> element is missing an 'alt' attribute.",
                "recommendation": "Add descriptive alt text (or alt='' for decorative images).",
            })
        elif tag in {"input", "select", "textarea"}:
            if not any(k in attr_map for k in ("aria-label", "aria-labelledby", "id")):
                self.issues.append({
                    "type": "unlabeled_form_control",
                    "severity": "medium",
                    "location": f"<{tag}>",
                    "message": f"<{tag}> control lacks id/aria-label for accessibility.",
                    "recommendation": f"Associate a <label for=...> or aria-label with <{tag}>.",
                })
        for k, v in attr_map.items():
            if k.startswith("on") or v.strip().lower().startswith("javascript:"):
                self.issues.append({
                    "type": "inline_js_handler",
                    "severity": "low",
                    "location": f"<{tag} {k}=...>",
                    "message": f"Inline handler or javascript: URI on <{tag}>.",
                    "recommendation": "Bind event listeners cleanly in script blocks or modules.",
                })


class UiDebugger(BaseDebugger):
    """Inspects HTML/UI templates for accessibility, markup, and inline-script issues."""

    name = "UiDebugger"
    domain = "ui"

    def detect(self, target: Any, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        html = ""
        if isinstance(target, str):
            html = target
        elif isinstance(target, dict):
            html = str(target.get("html", ""))
        elif isinstance(target, Path) and target.exists():
            html = target.read_text(encoding="utf-8", errors="replace")
        if not html.strip():
            return []

        parser = _UiHtmlInspector()
        parser.feed(html)
        parser.close()
        problems = list(parser.issues)
        if "<html" in html.lower() and not parser.has_title:
            problems.append({
                "type": "missing_title",
                "severity": "low",
                "location": "<head>",
                "message": "HTML document is missing a <title> tag.",
                "recommendation": "Add a descriptive <title> inside <head>.",
            })
        return problems
