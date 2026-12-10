"""Browser-first Open Incursion Platform HTTP server, REST API, SSE stream, and 14-section UI."""

from __future__ import annotations

import argparse
import html
import json
import queue
import signal
import sys
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from src.open_incursion.config.urls import UrlConfig
from src.open_incursion.engine.master import MasterOrchestrator
from src.open_incursion.monitoring.events import ConnectionHealth, RealtimeEventPublisher
from src.open_incursion.providers.router import AiProviderRegistry, AiTaskRouter

PLATFORM_SECTIONS: tuple[dict[str, str], ...] = (
    {"id": "dashboard", "label": "Dashboard", "path": "/", "summary": "Platform overview, active projects, and live health."},
    {"id": "agents", "label": "Agents", "path": "/agents", "summary": "Planning, review, and orchestrator agent roles."},
    {"id": "skills", "label": "Skills", "path": "/skills", "summary": "Domain engineering skills and capability bindings."},
    {"id": "workflows", "label": "Workflows", "path": "/workflows", "summary": "3-mode planning and 16-section implementation workflows."},
    {"id": "integrations", "label": "Integrations", "path": "/integrations", "summary": "AI model inference providers and ChatGPT MCP host separation."},
    {"id": "mcp", "label": "MCP", "path": "/mcp", "summary": "External MCP servers and Open Incursion Core MCP server."},
    {"id": "projects", "label": "Projects", "path": "/projects", "summary": "Structured project planning and approval lifecycle."},
    {"id": "repositories", "label": "Repositories", "path": "/repositories", "summary": "Read-only repository audit targets and boundaries."},
    {"id": "memory", "label": "Memory", "path": "/memory", "summary": "Authoritative project memory, search, and conflict detection."},
    {"id": "automation", "label": "Automation", "path": "/automation", "summary": "Scheduled probes, handoff packaging, and workflow triggers."},
    {"id": "monitoring", "label": "Monitoring", "path": "/monitoring", "summary": "Real-time SSE event stream and connection health."},
    {"id": "configuration", "label": "Configuration", "path": "/configuration", "summary": "Environment URLs, named routes, and runtime settings."},
    {"id": "security", "label": "Security & Debugger", "path": "/security", "summary": "19 SaaS controls, RBAC debugger, 15-component diagnostics, and audit logs."},
    {"id": "execution_history", "label": "Execution History", "path": "/execution-history", "summary": "Audit trail of planning runs and independent reviews."},
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _render_platform_html(url_config: UrlConfig) -> str:
    """Render the self-contained 14-section browser-first Platform UI."""
    nav_items = "\n".join(
        f'<button class="nav-item" data-section="{html.escape(sec["id"])}" '
        f'data-path="{html.escape(sec["path"])}">'
        f'<span class="nav-dot"></span><span>{html.escape(sec["label"])}</span></button>'
        for sec in PLATFORM_SECTIONS
    )
    sections_json = json.dumps(PLATFORM_SECTIONS)
    routes_json = json.dumps(url_config.list_routes())
    env_label = html.escape(url_config.environment.upper())

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Open Incursion Platform</title>
  <style>
    :root {{
      --bg: #0b101b;
      --panel: #121a2b;
      --panel-alt: #182338;
      --border: #25334d;
      --text: #e6edf7;
      --muted: #93a4bf;
      --accent: #38bdf8;
      --accent-2: #818cf8;
      --ok: #34d399;
      --warn: #fbbf24;
      --err: #f87171;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      display: flex;
      min-height: 100vh;
    }}
    aside {{
      width: 248px;
      background: var(--panel);
      border-right: 1px solid var(--border);
      padding: 18px 12px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      flex-shrink: 0;
    }}
    .brand {{
      padding: 6px 10px 14px;
      border-bottom: 1px solid var(--border);
      margin-bottom: 8px;
    }}
    .brand h1 {{ font-size: 16px; margin: 0 0 4px; letter-spacing: 0.02em; }}
    .brand small {{ color: var(--muted); font-size: 12px; }}
    .nav-item {{
      display: flex;
      align-items: center;
      gap: 10px;
      width: 100%;
      background: transparent;
      color: var(--muted);
      border: 1px solid transparent;
      border-radius: 8px;
      padding: 8px 10px;
      font-size: 13px;
      text-align: left;
      cursor: pointer;
    }}
    .nav-item:hover {{ background: var(--panel-alt); color: var(--text); }}
    .nav-item.active {{
      background: rgba(56, 189, 248, 0.12);
      border-color: rgba(56, 189, 248, 0.35);
      color: var(--text);
      font-weight: 600;
    }}
    .nav-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--border);
      flex-shrink: 0;
    }}
    .nav-item.active .nav-dot {{ background: var(--accent); }}
    main {{
      flex: 1;
      padding: 24px 28px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }}
    header.topbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1px solid var(--border);
      padding-bottom: 14px;
    }}
    .pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
      background: var(--panel-alt);
      border: 1px solid var(--border);
      color: var(--muted);
    }}
    .pill.ok {{ color: var(--ok); border-color: rgba(52, 211, 153, 0.4); }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 16px;
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
    }}
    .card h3 {{ margin: 0 0 8px; font-size: 14px; color: var(--accent); }}
    .metric {{ font-size: 26px; font-weight: 700; margin: 4px 0; }}
    .muted {{ color: var(--muted); font-size: 13px; }}
    form.inline-form {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 10px;
    }}
    input, select, textarea {{
      background: var(--bg);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 8px 10px;
      font-size: 13px;
    }}
    button.primary {{
      background: var(--accent);
      color: #06121f;
      border: none;
      border-radius: 6px;
      padding: 8px 14px;
      font-weight: 600;
      cursor: pointer;
    }}
    pre {{
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      font-size: 12px;
      overflow-x: auto;
      max-height: 360px;
      margin: 8px 0 0;
    }}
  </style>
</head>
<body>
  <aside aria-label="Platform Sections">
    <div class="brand">
      <h1>Open Incursion</h1>
      <small>One Core. Every Engineering Workflow.</small>
    </div>
    {nav_items}
  </aside>
  <main>
    <header class="topbar">
      <div>
        <h2 id="section-title" style="margin:0 0 4px;">Dashboard</h2>
        <div id="section-summary" class="muted">Platform overview, active projects, and live health.</div>
      </div>
      <div style="display:flex;gap:8px;align-items:center;">
        <span class="pill">ENV: {env_label}</span>
        <span id="sse-pill" class="pill">SSE: Connecting...</span>
      </div>
    </header>

    <section id="section-content"></section>

    <section class="card">
      <h3>Quick Actions — Planning &amp; Independent Review</h3>
      <form id="planning-form" class="inline-form">
        <input name="project_id" value="demo-project" placeholder="Project ID" required />
        <input name="title" value="Open Incursion Demo" placeholder="Project Title" required />
        <select name="mode">
          <option value="new_project">new_project</option>
          <option value="existing_project">existing_project (read-only)</option>
          <option value="implementation_planning">implementation_planning</option>
        </select>
        <input name="description" value="Browser-first engineering plan" placeholder="Description" />
        <button type="submit" class="primary">Execute Planning</button>
      </form>
      <form id="review-form" class="inline-form">
        <input name="project_id" value="demo-project" placeholder="Project ID" required />
        <input name="artifact_id" id="review-artifact-id" value="plan-001" placeholder="Artifact / Plan ID" required />
        <button type="submit" class="primary">Run Independent Review</button>
      </form>
      <pre id="action-output">Ready. Submit a planning or review action above.</pre>
    </section>

    <section class="card">
      <h3>Live Event Stream (SSE /api/v1/events)</h3>
      <pre id="sse-log">Waiting for events...</pre>
    </section>
  </main>

  <script>
    const SECTIONS = {sections_json};
    const ROUTES = {routes_json};
    const state = {{ activeSection: "dashboard", data: {{}} }};

    function findSectionByPath(pathname) {{
      return SECTIONS.find(s => s.path === pathname) || SECTIONS[0];
    }}

    async function fetchJson(url) {{
      const res = await fetch(url);
      return await res.json();
    }}

    async function refreshAll() {{
      const [health, overview, mcpServers, mcpCore, providers, memory, urls] = await Promise.all([
        fetchJson("/api/v1/health"),
        fetchJson("/api/v1/overview"),
        fetchJson("/api/v1/mcp/servers"),
        fetchJson("/api/v1/mcp/core"),
        fetchJson("/api/v1/providers"),
        fetchJson("/api/v1/memory"),
        fetchJson("/api/v1/urls")
      ]);
      state.data = {{ health, overview, mcpServers, mcpCore, providers, memory, urls }};
      renderSection();
    }}

    function renderSection() {{
      const sec = SECTIONS.find(s => s.id === state.activeSection) || SECTIONS[0];
      document.getElementById("section-title").textContent = sec.label;
      document.getElementById("section-summary").textContent = sec.summary;
      document.querySelectorAll(".nav-item").forEach(btn => {{
        btn.classList.toggle("active", btn.dataset.section === sec.id);
      }});
      const container = document.getElementById("section-content");
      const d = state.data;
      if (!d.overview) {{
        container.innerHTML = '<div class="card"><div class="muted">Loading platform telemetry...</div></div>';
        return;
      }}
      const cards = {{
        dashboard: `
          <div class="grid">
            <div class="card"><h3>Platform Status</h3><div class="metric">${{d.health.status}}</div><div class="muted">Checked: ${{d.health.timestamp}}</div></div>
            <div class="card"><h3>AI Providers</h3><div class="metric">${{d.providers.registry.summary.configured_providers}} / ${{d.providers.registry.summary.total_providers}}</div><div class="muted">Configured direct inference providers</div></div>
            <div class="card"><h3>MCP Servers</h3><div class="metric">${{(d.mcpServers.servers || []).length}}</div><div class="muted">Truthful status tracking active</div></div>
            <div class="card"><h3>Memory Records</h3><div class="metric">${{(d.memory.records || []).length}}</div><div class="muted">Authoritative records stored</div></div>
          </div>`,
        integrations: `<div class="card"><h3>AI Providers &amp; Host Separation</h3><pre>${{JSON.stringify(d.providers, null, 2)}}</pre></div>`,
        mcp: `<div class="card"><h3>MCP Servers &amp; Core Server</h3><pre>${{JSON.stringify({{ servers: d.mcpServers, core: d.mcpCore }}, null, 2)}}</pre></div>`,
        memory: `<div class="card"><h3>Memory Snapshot</h3><pre>${{JSON.stringify(d.memory, null, 2)}}</pre></div>`,
        configuration: `<div class="card"><h3>URL Configuration &amp; 14 Named Routes</h3><pre>${{JSON.stringify(d.urls, null, 2)}}</pre></div>`,
        monitoring: `<div class="card"><h3>Connection Health</h3><pre>${{JSON.stringify(d.health, null, 2)}}</pre></div>`
      }};
      container.innerHTML = cards[sec.id] || `<div class="card"><h3>${{sec.label}}</h3><pre>${{JSON.stringify(d.overview, null, 2)}}</pre></div>`;
    }}

    document.querySelectorAll(".nav-item").forEach(btn => {{
      btn.addEventListener("click", () => {{
        state.activeSection = btn.dataset.section;
        history.pushState({{}}, "", btn.dataset.path);
        renderSection();
      }});
    }});

    document.getElementById("planning-form").addEventListener("submit", async (e) => {{
      e.preventDefault();
      const fd = new FormData(e.target);
      const body = Object.fromEntries(fd.entries());
      const res = await fetch("/api/v1/planning/execute", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify(body)
      }});
      const json = await res.json();
      if (json.plan && json.plan.plan_id) {{
        document.getElementById("review-artifact-id").value = json.plan.plan_id;
      }}
      document.getElementById("action-output").textContent = JSON.stringify(json, null, 2);
      refreshAll();
    }});

    document.getElementById("review-form").addEventListener("submit", async (e) => {{
      e.preventDefault();
      const fd = new FormData(e.target);
      const body = Object.fromEntries(fd.entries());
      const res = await fetch("/api/v1/review/run", {{
        method: "POST",
        headers: {{ "Content-Type": "application/json" }},
        body: JSON.stringify(body)
      }});
      const json = await res.json();
      document.getElementById("action-output").textContent = JSON.stringify(json, null, 2);
      refreshAll();
    }});

    const es = new EventSource("/api/v1/events");
    es.onopen = () => {{
      const pill = document.getElementById("sse-pill");
      pill.textContent = "SSE: Connected";
      pill.classList.add("ok");
    }};
    es.onerror = () => {{
      const pill = document.getElementById("sse-pill");
      pill.textContent = "SSE: Reconnecting";
      pill.classList.remove("ok");
    }};
    es.onmessage = (evt) => appendLog(evt.data);
    ["connected", "health.updated", "planning.executed", "review.completed"].forEach(type => {{
      es.addEventListener(type, (evt) => appendLog(`[${{type}}] ${{evt.data}}`));
    }});
    function appendLog(line) {{
      const el = document.getElementById("sse-log");
      el.textContent = `${{line}}\n` + el.textContent.slice(0, 4000);
    }}

    state.activeSection = findSectionByPath(window.location.pathname).id;
    refreshAll();
  </script>
</body>
</html>
"""


class PlatformServer(ThreadingHTTPServer):
    """Threaded HTTP server carrying Open Incursion platform dependencies."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[BaseHTTPRequestHandler],
        *,
        orchestrator: MasterOrchestrator,
        url_config: UrlConfig,
        provider_registry: AiProviderRegistry,
        provider_router: AiTaskRouter,
        event_publisher: RealtimeEventPublisher,
    ) -> None:
        self.orchestrator = orchestrator
        self.url_config = url_config
        self.provider_registry = provider_registry
        self.provider_router = provider_router
        self.event_publisher = event_publisher
        super().__init__(server_address, RequestHandlerClass)


class PlatformRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the Platform UI, REST API, and SSE stream."""

    protocol_version = "HTTP/1.1"
    server: PlatformServer

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress noisy stderr logging during embedded/test runs.
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, status: int, html_body: str) -> None:
        body = html_body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length_header = self.headers.get("Content-Length", "0")
        try:
            content_length = int(length_header)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header") from exc
        if content_length <= 0:
            return {}
        raw = self.rfile.read(content_length)
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Request body must be valid JSON") from exc
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object")
        return parsed

    def do_GET(self) -> None:
        try:
            self.server.url_config.reject_credentials_in_query(self.path)
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        ui_paths = set(self.server.url_config.list_routes().values())

        if path in ui_paths:
            self._send_html(HTTPStatus.OK, _render_platform_html(self.server.url_config))
            return

        if path == "/api/v1/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "timestamp": _utc_now_iso(),
                    "connections": self.server.event_publisher.list_health(),
                    "recent_events_count": len(self.server.event_publisher.recent_events(limit=50)),
                },
            )
            return

        if path == "/api/v1/overview":
            project_id = query.get("project_id", [None])[0]
            overview = self.server.orchestrator.get_overview(project_id=project_id)
            overview["sections"] = list(PLATFORM_SECTIONS)
            overview["routes"] = self.server.url_config.list_routes()
            self._send_json(HTTPStatus.OK, overview)
            return

        if path == "/api/v1/mcp/servers":
            self._send_json(HTTPStatus.OK, self.server.orchestrator.get_mcp_servers_status())
            return

        if path == "/api/v1/mcp/core":
            self._send_json(HTTPStatus.OK, self.server.orchestrator.get_core_mcp_info())
            return

        if path == "/api/v1/providers":
            self._send_json(
                HTTPStatus.OK,
                {
                    "registry": self.server.provider_registry.snapshot(),
                    "usage": self.server.provider_router.get_usage_summary(),
                    "orchestrator_providers": self.server.orchestrator.get_providers_status(),
                },
            )
            return

        if path == "/api/v1/memory":
            project_id = query.get("project_id", [None])[0]
            search_query = query.get("q", [""])[0]
            self._send_json(
                HTTPStatus.OK,
                self.server.orchestrator.get_memory_snapshot(
                    project_id=project_id,
                    query=search_query,
                ),
            )
            return

        if path == "/api/v1/urls":
            cfg = self.server.url_config
            self._send_json(
                HTTPStatus.OK,
                {
                    "environment": cfg.environment,
                    "base_url": cfg.base_url,
                    "dev_base_url": cfg.dev_base_url,
                    "prod_base_url": cfg.prod_base_url,
                    "routes": cfg.list_routes(),
                },
            )
            return

        if path == "/api/v1/events":
            once = query.get("once", ["0"])[0] == "1"
            self._handle_sse(once=once)
            return

        if path == "/api/v1/security/overview":
            self._send_json(HTTPStatus.OK, self.server.orchestrator.security_overview())
            return

        if path == "/api/v1/security/controls":
            self._send_json(HTTPStatus.OK, self.server.orchestrator.security_controls())
            return

        if path == "/api/v1/security/rbac":
            self._send_json(HTTPStatus.OK, self.server.orchestrator.security_rbac())
            return

        if path == "/api/v1/debugger/overview":
            self._send_json(HTTPStatus.OK, self.server.orchestrator.debugger_overview())
            return

        if path == "/api/v1/debugger/sessions":
            limit = int(query.get("limit", ["20"])[0])
            self._send_json(HTTPStatus.OK, self.server.orchestrator.debugger_sessions(limit=limit))
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Not found: {path}"})

    def do_POST(self) -> None:
        try:
            self.server.url_config.reject_credentials_in_query(self.path)
            body = self._read_json_body()
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        path = urlparse(self.path).path

        if path == "/api/v1/planning/execute":
            try:
                result = self.server.orchestrator.execute_planning(
                    project_id=str(body.get("project_id", "default-project")),
                    mode=str(body.get("mode", "new_project")),
                    title=str(body.get("title", "Untitled Project")),
                    description=str(body.get("description", "")),
                    project_type=str(body.get("project_type", "web_app")),
                    target_path=body.get("target_path"),
                    requirements=body.get("requirements"),
                    author=str(body.get("author", "platform-ui")),
                )
            except (TypeError, ValueError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            self.server.event_publisher.publish(
                event_type="planning.executed",
                source="planning_engine",
                payload={
                    "project_id": result.get("project_id", body.get("project_id")),
                    "mode": body.get("mode", "new_project"),
                },
            )
            self._send_json(HTTPStatus.OK, result)
            return

        if path == "/api/v1/debugger/diagnose":
            res = self.server.orchestrator.diagnose(
                target=body.get("target"),
                problem_description=str(body.get("problem_description", "")),
                domains=body.get("domains"),
                context=body.get("context"),
            )
            self._send_json(HTTPStatus.OK, res)
            return

        if path == "/api/v1/security/ai-review":
            res = self.server.orchestrator.ai_security_review(
                target=body.get("target"),
                provider=body.get("provider"),
                ai_findings=body.get("ai_findings"),
            )
            self._send_json(HTTPStatus.OK, res)
            return

        if path == "/api/v1/review/run":
            project_id = body.get("project_id")
            artifact_id = body.get("artifact_id")
            if not project_id or not artifact_id:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": "Both 'project_id' and 'artifact_id' are required."},
                )
                return
            try:
                result = self.server.orchestrator.run_independent_review(
                    project_id=str(project_id),
                    artifact_id=str(artifact_id),
                    fresh_context_available=bool(body.get("fresh_context_available", True)),
                    reviewer_ids=body.get("reviewer_ids"),
                )
            except (TypeError, ValueError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                return

            self.server.event_publisher.publish(
                event_type="review.completed",
                source="independent_review",
                payload={
                    "project_id": str(project_id),
                    "artifact_id": str(artifact_id),
                    "lifecycle_state": result.get("lifecycle_state"),
                },
            )
            self._send_json(HTTPStatus.OK, result)
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Not found: {path}"})

    def _handle_sse(self, *, once: bool = False) -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close" if once else "keep-alive")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

        initial = self.server.event_publisher.publish(
            event_type="connected",
            source="platform_server",
            payload={
                "status": "connected",
                "connections": self.server.event_publisher.list_health(),
            },
        )
        try:
            self.wfile.write(initial.to_sse().encode("utf-8"))
            self.wfile.flush()
            if once:
                return

            sub_queue = self.server.event_publisher.subscribe()
            try:
                while True:
                    try:
                        event = sub_queue.get(timeout=15.0)
                        chunk = event.to_sse().encode("utf-8")
                    except queue.Empty:
                        chunk = b": heartbeat\n\n"
                    self.wfile.write(chunk)
                    self.wfile.flush()
            finally:
                self.server.event_publisher.unsubscribe(sub_queue)
        except (BrokenPipeError, ConnectionResetError, OSError):
            return


def create_server(
    host: str = "127.0.0.1",
    port: int = 0,
    *,
    orchestrator: MasterOrchestrator | None = None,
    url_config: UrlConfig | None = None,
    provider_registry: AiProviderRegistry | None = None,
    provider_router: AiTaskRouter | None = None,
    event_publisher: RealtimeEventPublisher | None = None,
) -> PlatformServer:
    """Create a configured PlatformServer bound to host:port (port 0 = ephemeral)."""
    registry = provider_registry or AiProviderRegistry()
    router = provider_router or AiTaskRouter(registry=registry)
    publisher = event_publisher or RealtimeEventPublisher()
    cfg = url_config or UrlConfig()
    orch = orchestrator or MasterOrchestrator(
        provider_registry=registry,
        provider_router=router,
        event_publisher=publisher,
        url_config=cfg,
    )

    publisher.update_health(
        ConnectionHealth(
            connection_id="open_incursion_core_mcp",
            connection_type="core_mcp",
            status="CONNECTED",
            transport_status="CONNECTED",
            authentication_status="NOT_REQUIRED",
            protocol_status="READY",
            capability_status="VERIFIED",
            provider_status="HEALTHY",
            permission_status="READ_ONLY",
            recent_execution_status="OK",
            verified_capabilities=["planning_summary_read", "stages_read", "requirements_read", "artifacts_read"],
            last_success_at=_utc_now_iso(),
            latency_ms=1.0,
            status_source="INITIAL_STATE",
            diagnostic_message="In-process read-only Core MCP server active.",
        )
    )

    return PlatformServer(
        (host, port),
        PlatformRequestHandler,
        orchestrator=orch,
        url_config=cfg,
        provider_registry=registry,
        provider_router=router,
        event_publisher=publisher,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint that launches the browser-first Platform HTTP server."""
    parser = argparse.ArgumentParser(
        prog="open-incursion-platform",
        description="Start the Open Incursion browser-first Platform UI and REST/SSE server.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8787, help="Bind port (default: 8787)")
    parser.add_argument("--env", choices=("dev", "prod"), default="dev", help="URL environment")
    args = parser.parse_args(argv)

    cfg = UrlConfig(environment=args.env, dev_base_url=f"http://{args.host}:{args.port}")
    server = create_server(host=args.host, port=args.port, url_config=cfg)
    actual_host, actual_port = server.server_address[:2]
    print(f"Open Incursion Platform listening on http://{actual_host}:{actual_port}/", flush=True)

    def _handle_signal(_signum: int, _frame: Any) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, _handle_signal)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
