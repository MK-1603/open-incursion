"""Daily Intelligence Report Generator (Phase 18)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List
import uuid

from src.openclone.evolution.store import EvolutionStore
from src.openclone.system_intel.engine import SystemIntelligenceEngine


class DailyIntelligenceReporter:
    """Generates and persists daily intelligence reports from real DB & health data."""

    def __init__(self, store: EvolutionStore, system_intel: SystemIntelligenceEngine):
        self.store = store
        self.system_intel = system_intel

    def generate_report(self) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        report_id = f"rep-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6]}"
        health = self.system_intel.generate_health_report()

        with self.store.connect() as conn:
            discoveries = [
                dict(r)
                for r in conn.execute(
                    "SELECT id, name, category, source_url, version, credibility, status, recommendation FROM discoveries ORDER BY retrieved_at DESC LIMIT 50"
                ).fetchall()
            ]
            gaps = [
                dict(r)
                for r in conn.execute(
                    "SELECT gap_id, problem_description, risk_level, status, priority_score FROM capability_gaps ORDER BY priority_score DESC LIMIT 50"
                ).fetchall()
            ]
            approvals = [
                dict(r)
                for r in conn.execute(
                    "SELECT proposal_id, update_level, title, status FROM update_proposals WHERE status = 'PENDING'"
                ).fetchall()
            ]
            scans = [
                dict(r)
                for r in conn.execute(
                    "SELECT scan_id, scan_type, status, sources_queried, discoveries_found, errors_json, completed_at FROM scan_history ORDER BY completed_at DESC LIMIT 10"
                ).fetchall()
            ]
            knowledge_count = conn.execute("SELECT COUNT(*) FROM knowledge_records").fetchone()[0]

        failed_scans = [s for s in scans if s["status"] != "SUCCEEDED"]
        report = {
            "report_id": report_id,
            "report_date": now.strftime("%Y-%m-%d"),
            "generated_at": now.isoformat(),
            "system_health": {
                "overall_status": health.overall_status,
                "modules_count": health.modules_count,
                "agent_count": health.agent_count,
                "mcp_tool_count": health.mcp_tool_count,
                "latency_ms": health.latency_ms,
            },
            "discoveries_count": len(discoveries),
            "discoveries": discoveries,
            "new_ai_models": [d for d in discoveries if d["category"] == "ai_models"],
            "new_ai_tools": [d for d in discoveries if d["category"] == "ai_tools"],
            "framework_updates": [d for d in discoveries if d["category"] == "developer_ecosystem"],
            "agent_ecosystem_updates": [d for d in discoveries if d["category"] == "agent_ecosystem"],
            "security_advisories": [d for d in discoveries if d["category"] == "security"],
            "capability_gaps": gaps,
            "pending_approvals": approvals,
            "knowledge_records_count": knowledge_count,
            "recent_scans": scans,
            "failed_scans": failed_scans,
        }

        with self.store.connect() as conn:
            conn.execute(
                "INSERT INTO daily_reports (report_id, report_date, generated_at, report_json) VALUES (?, ?, ?, ?)",
                (report_id, report["report_date"], report["generated_at"], json.dumps(report)),
            )

        self.store.emit_event("DAILY_REPORT_GENERATED", "DailyIntelligenceReporter", {"report_id": report_id})
        return report

    def list_reports(self, limit: int = 30) -> List[Dict[str, Any]]:
        with self.store.connect() as conn:
            rows = conn.execute(
                "SELECT report_json FROM daily_reports ORDER BY generated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [json.loads(r["report_json"]) for r in rows]
