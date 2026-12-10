"""Evolution Center Dashboard HTTP + SSE Server (Phase 17).

Serves the 17-section Evolution Center UI and real-time REST/SSE endpoints
backed directly by EvolutionEngine and SystemIntelligenceEngine (no simulated data).
"""
from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
from typing import Any, Dict, Optional, Tuple
from urllib.parse import parse_qs, urlparse

from src.openclone.evolution.engine import EvolutionEngine


EVOLUTION_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>OpenClone Evolution Center</title>
<style>
  :root {
    --bg: #0b1020; --surface: #131a2e; --border: #25304d;
    --text: #e6ecf8; --muted: #8f9bb8; --accent: #38bdf8;
    --ok: #10b981; --warn: #f59e0b; --err: #ef4444;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background: var(--bg); color: var(--text); display: flex; min-height: 100vh; }
  nav { width: 250px; background: var(--surface); border-right: 1px solid var(--border); padding: 16px; overflow-y: auto; }
  nav h1 { font-size: 16px; margin: 0 0 12px; color: var(--accent); }
  nav button { display: block; width: 100%; text-align: left; background: transparent; color: var(--muted); border: 0; padding: 8px 10px; border-radius: 6px; cursor: pointer; font-size: 13px; }
  nav button:hover, nav button.active { background: #1d2742; color: var(--text); }
  main { flex: 1; padding: 24px; overflow-y: auto; }
  .topbar { display: flex; gap: 12px; align-items: center; justify-content: space-between; margin-bottom: 20px; border-bottom: 1px solid var(--border); padding-bottom: 12px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 20px; }
  .card { background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 14px; }
  .card h3 { margin: 0 0 6px; font-size: 12px; color: var(--muted); text-transform: uppercase; }
  .card .val { font-size: 22px; font-weight: 700; }
  .btn { background: var(--accent); color: #05111d; border: 0; padding: 8px 14px; border-radius: 6px; font-weight: 600; cursor: pointer; }
  .badge { padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }
  .ok { background: rgba(16,185,129,.18); color: var(--ok); }
  .warn { background: rgba(245,158,11,.18); color: var(--warn); }
  .err { background: rgba(239,68,68,.18); color: var(--err); }
  pre { background: #090d1a; border: 1px solid var(--border); padding: 12px; border-radius: 6px; overflow-x: auto; font-size: 12px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; }
  th, td { text-align: left; padding: 8px; border-bottom: 1px solid var(--border); }
</style>
</head>
<body>
<nav>
  <h1>OpenClone Evolution Center</h1>
  <div id="nav-items"></div>
</nav>
<main>
  <div class="topbar">
    <div><strong id="section-title">Evolution Overview</strong> <span id="stream-status" class="badge ok">LIVE</span></div>
    <div>
      <button class="btn" onclick="triggerScan()">Run Discovery Scan</button>
      <button class="btn" onclick="generateReport()">Daily Report</button>
    </div>
  </div>
  <div id="content">Loading real-time evolution data...</div>
</main>
<script>
const SECTIONS = [
  ["overview", "1. Evolution Overview"],
  ["feed", "2. Live Intelligence Feed"],
  ["discovery", "3. Technology Discovery"],
  ["models", "4. AI Model Intelligence"],
  ["tools", "5. AI Tools Intelligence"],
  ["dev", "6. Developer Ecosystem"],
  ["agents", "7. Agent Ecosystem"],
  ["security", "8. Security Intelligence"],
  ["gaps", "9. Capability Gap Analysis"],
  ["proposals", "10. Improvement Proposals"],
  ["knowledge", "11. Knowledge Evolution"],
  ["updates", "12. Update Management"],
  ["compat", "13. Compatibility Testing"],
  ["approvals", "14. Approval Center"],
  ["history", "15. Version History"],
  ["rollback", "16. Rollback Management"],
  ["settings", "17. Evolution Settings"]
];
let currentSection = "overview";
let state = {};

function renderNav() {
  const el = document.getElementById("nav-items");
  el.innerHTML = SECTIONS.map(([id, label]) =>
    `<button class="${id===currentSection?'active':''}" onclick="selectSection('${id}','${label}')">${label}</button>`
  ).join("");
}
function selectSection(id, label) {
  currentSection = id;
  document.getElementById("section-title").textContent = label;
  renderNav();
  renderContent();
}
async function refreshAll() {
  const [ov, disc, gaps, know, rep, app, evts] = await Promise.all([
    fetch("/api/evolution/overview").then(r=>r.json()),
    fetch("/api/evolution/discoveries").then(r=>r.json()),
    fetch("/api/evolution/gaps").then(r=>r.json()),
    fetch("/api/evolution/knowledge").then(r=>r.json()),
    fetch("/api/evolution/reports").then(r=>r.json()),
    fetch("/api/evolution/approvals").then(r=>r.json()),
    fetch("/api/evolution/events").then(r=>r.json())
  ]);
  state = { ov, disc: disc.items||[], gaps: gaps.items||[], know: know.items||[], rep: rep.items||[], app: app.items||[], evts: evts.items||[] };
  renderContent();
}
async function triggerScan() {
  await fetch("/api/evolution/scan", { method: "POST" });
  await refreshAll();
}
async function generateReport() {
  await fetch("/api/evolution/report", { method: "POST" });
  await refreshAll();
}
async function approveProposal(id) {
  await fetch("/api/evolution/approve", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({proposal_id: id, approver: "dashboard-admin"}) });
  await refreshAll();
}
function renderContent() {
  const c = document.getElementById("content");
  if (!state.ov) { c.textContent = "Loading..."; return; }
  const counts = state.ov.counts || {};
  const health = state.ov.system_health || {};
  if (currentSection === "overview") {
    c.innerHTML = `<div class="grid">
      <div class="card"><h3>System Status</h3><div class="val">${health.overall_status||'UNKNOWN'}</div></div>
      <div class="card"><h3>Modules</h3><div class="val">${health.modules_count||0}</div></div>
      <div class="card"><h3>Verified Discoveries</h3><div class="val">${counts.verified_discoveries||0}</div></div>
      <div class="card"><h3>Open Gaps</h3><div class="val">${counts.gaps_open||0}</div></div>
      <div class="card"><h3>Pending Approvals</h3><div class="val">${counts.proposals_pending||0}</div></div>
      <div class="card"><h3>Knowledge Records</h3><div class="val">${counts.knowledge_records||0}</div></div>
    </div><pre>${JSON.stringify(state.ov, null, 2)}</pre>`;
  } else if (currentSection === "feed") {
    c.innerHTML = `<table><tr><th>Time</th><th>Type</th><th>Source</th><th>Payload</th></tr>${
      state.evts.slice(-30).reverse().map(e=>`<tr><td>${e.created_at}</td><td>${e.event_type}</td><td>${e.source}</td><td><code>${JSON.stringify(e.payload)}</code></td></tr>`).join("")
    }</table>`;
  } else if (["discovery","models","tools","dev","agents","security"].includes(currentSection)) {
    const catMap = {models:"ai_models", tools:"ai_tools", dev:"developer_ecosystem", agents:"agent_ecosystem", security:"security"};
    const items = currentSection === "discovery" ? state.disc : state.disc.filter(d=>d.category === catMap[currentSection]);
    c.innerHTML = `<table><tr><th>Name</th><th>Category</th><th>Version</th><th>Credibility</th><th>Status</th><th>Source</th></tr>${
      items.map(d=>`<tr><td>${d.name}</td><td>${d.category}</td><td>${d.version}</td><td>${d.credibility}</td><td>${d.status}</td><td>${d.source_url}</td></tr>`).join("")
    }</table>`;
  } else if (currentSection === "gaps" || currentSection === "proposals") {
    c.innerHTML = `<table><tr><th>ID</th><th>Problem</th><th>Risk</th><th>Priority</th><th>Status</th></tr>${
      state.gaps.map(g=>`<tr><td>${g.gap_id}</td><td>${g.problem_description}</td><td>${g.risk_level}</td><td>${g.priority_score}</td><td>${g.status}</td></tr>`).join("")
    }</table>`;
  } else if (currentSection === "knowledge") {
    c.innerHTML = `<table><tr><th>ID</th><th>Topic</th><th>Version</th><th>Confidence</th><th>Source</th></tr>${
      state.know.map(k=>`<tr><td>${k.record_id}</td><td>${k.topic}</td><td>v${k.version}</td><td>${k.confidence}</td><td>${k.source_url}</td></tr>`).join("")
    }</table>`;
  } else if (["approvals","updates","history","rollback"].includes(currentSection)) {
    c.innerHTML = `<table><tr><th>Proposal</th><th>Level</th><th>Title</th><th>Status</th><th>Action</th></tr>${
      state.app.map(p=>`<tr><td>${p.proposal_id}</td><td>L${p.update_level}</td><td>${p.title}</td><td>${p.status}</td><td>${p.status==='PENDING'?`<button class="btn" onclick="approveProposal('${p.proposal_id}')">Approve</button>`:'-'}</td></tr>`).join("")
    }</table>`;
  } else if (currentSection === "compat") {
    c.innerHTML = `<pre>${JSON.stringify(health.ai_providers||[], null, 2)}</pre>`;
  } else {
    c.innerHTML = `<pre>${JSON.stringify({scheduler: state.ov.scheduler, sources: state.ov.sources, reports: state.rep.slice(0,3)}, null, 2)}</pre>`;
  }
}
renderNav();
refreshAll();
if (window.EventSource) {
  const es = new EventSource("/api/evolution/stream");
  es.onmessage = () => refreshAll();
  es.onerror = () => { document.getElementById("stream-status").textContent = "POLLING"; setInterval(refreshAll, 5000); };
} else {
  setInterval(refreshAll, 5000);
}
</script>
</body>
</html>
"""


def _make_handler(engine: EvolutionEngine):
    class EvolutionHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, data: Any, status: int = 200) -> None:
            body = json.dumps(data, default=str).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/" or path == "/evolution":
                body = EVOLUTION_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return

            if path == "/api/evolution/overview":
                self._send_json(engine.get_overview())
                return
            if path == "/api/evolution/discoveries":
                self._send_json({"items": engine.list_discoveries()})
                return
            if path == "/api/evolution/gaps":
                self._send_json({"items": engine.gap_detector.list_gaps()})
                return
            if path == "/api/evolution/knowledge":
                q = parse_qs(parsed.query).get("q", [""])[0]
                self._send_json({"items": engine.knowledge.search(q)})
                return
            if path == "/api/evolution/reports":
                self._send_json({"items": engine.reporter.list_reports()})
                return
            if path == "/api/evolution/approvals":
                self._send_json({"items": engine.list_proposals()})
                return
            if path == "/api/evolution/events":
                since = int(parse_qs(parsed.query).get("since", ["0"])[0])
                self._send_json({"items": engine.store.list_events(since_seq=since)})
                return
            if path == "/api/evolution/stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                events = engine.store.list_events(limit=10)
                payload = json.dumps({"events": events}, default=str)
                self.wfile.write(f"data: {payload}\n\n".encode("utf-8"))
                self.wfile.flush()
                return

            self._send_json({"error": "Not found"}, status=404)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            try:
                body = json.loads(raw_body) if raw_body.strip() else {}
            except Exception:
                self._send_json({"error": "Invalid JSON"}, status=400)
                return

            if path == "/api/evolution/scan":
                res = engine.run_discovery_scan(scan_type=body.get("scan_type", "manual"))
                self._send_json(res)
                return
            if path == "/api/evolution/report":
                res = engine.reporter.generate_report()
                self._send_json(res)
                return
            if path == "/api/evolution/approve":
                try:
                    res = engine.approve_proposal(
                        proposal_id=body["proposal_id"],
                        approver=body.get("approver", "human-operator"),
                    )
                    self._send_json(res)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, status=400)
                return

            self._send_json({"error": "Not found"}, status=404)

    return EvolutionHandler


class EvolutionDashboardServer:
    """Manages local Evolution Center HTTP/SSE server bound to 127.0.0.1."""

    def __init__(self, engine: EvolutionEngine, host: str = "127.0.0.1", port: int = 0):
        self.engine = engine
        self.server = ThreadingHTTPServer((host, port), _make_handler(engine))
        self.host = host
        self.port = self.server.server_address[1]
        self._thread: Optional[threading.Thread] = None

    def start(self) -> Tuple[str, int]:
        if self._thread and self._thread.is_alive():
            return self.host, self.port
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()
        return self.host, self.port

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
