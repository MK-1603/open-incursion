"""Self-Improvement Feedback Loop Engine (Phase 19)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional
import uuid

from src.openclone.evolution.store import EvolutionStore


class FeedbackLoopEngine:
    """Connects Master Agent execution telemetry to Evolution improvement proposals."""

    def __init__(self, store: EvolutionStore):
        self.store = store

    def record_execution(
        self,
        agent_id: str,
        task_id: str,
        success: bool,
        latency_ms: float = 0.0,
        token_count: int = 0,
        error_type: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> str:
        event_id = f"fb-{uuid.uuid4().hex[:10]}"
        now = datetime.now(timezone.utc).isoformat()
        with self.store.connect() as conn:
            conn.execute(
                """
                INSERT INTO feedback_events (
                    event_id, agent_id, task_id, success, latency_ms, token_count,
                    error_type, error_message, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (event_id, agent_id, task_id, 1 if success else 0, latency_ms, token_count, error_type, error_message, now),
            )
        self.store.emit_event(
            "FEEDBACK_RECORDED",
            "FeedbackLoopEngine",
            {"event_id": event_id, "agent_id": agent_id, "success": success},
        )
        return event_id

    def analyze_weaknesses(self, failure_threshold: int = 2) -> List[Dict[str, Any]]:
        with self.store.connect() as conn:
            rows = conn.execute(
                """
                SELECT agent_id,
                       COUNT(*) as total_runs,
                       SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failures,
                       AVG(latency_ms) as avg_latency_ms,
                       SUM(token_count) as total_tokens
                FROM feedback_events
                GROUP BY agent_id
                """
            ).fetchall()

        proposals: List[Dict[str, Any]] = []
        now = datetime.now(timezone.utc).isoformat()
        for r in rows:
            if r["failures"] >= failure_threshold:
                target = f"agent:{r['agent_id']}"
                with self.store.connect() as conn:
                    existing = conn.execute(
                        "SELECT proposal_id FROM update_proposals WHERE target_module = ? AND status = 'PENDING'",
                        (target,),
                    ).fetchone()
                    if existing:
                        continue
                    prop_id = f"PROP-FB-{uuid.uuid4().hex[:6].upper()}"
                    title = f"Improve reliability for agent '{r['agent_id']}' ({r['failures']}/{r['total_runs']} failures)"
                    conn.execute(
                        """
                        INSERT INTO update_proposals (
                            proposal_id, update_level, title, description, target_module,
                            status, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            prop_id,
                            3,
                            title,
                            f"Detected {r['failures']} recurring failures; avg latency {round(r['avg_latency_ms'] or 0, 1)}ms.",
                            target,
                            "PENDING",
                            now,
                            now,
                        ),
                    )
                proposals.append({
                    "proposal_id": prop_id,
                    "agent_id": r["agent_id"],
                    "failures": r["failures"],
                    "total_runs": r["total_runs"],
                    "title": title,
                })
        return proposals

    def get_metrics(self) -> Dict[str, Any]:
        with self.store.connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successes,
                       AVG(latency_ms) as avg_latency_ms,
                       SUM(token_count) as total_tokens
                FROM feedback_events
                """
            ).fetchone()
        total = int(row["total"] or 0)
        successes = int(row["successes"] or 0)
        return {
            "total_executions": total,
            "success_count": successes,
            "success_rate": round(successes / total, 4) if total else 1.0,
            "avg_latency_ms": round(float(row["avg_latency_ms"] or 0.0), 2),
            "total_tokens": int(row["total_tokens"] or 0),
        }
