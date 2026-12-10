"""Persistent SQLite store for OpenClone Evolution Engine (OEE)."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import threading
import uuid
from typing import Any, Dict, Iterator, List, Optional


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS discoveries (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_type TEXT NOT NULL,
    version TEXT NOT NULL,
    release_date TEXT,
    retrieved_at TEXT NOT NULL,
    last_verified_at TEXT,
    credibility TEXT NOT NULL,
    confidence REAL NOT NULL,
    summary TEXT NOT NULL,
    recommendation TEXT NOT NULL,
    status TEXT NOT NULL,
    content_hash TEXT NOT NULL UNIQUE,
    workspace_id TEXT NOT NULL DEFAULT 'default',
    raw_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS knowledge_records (
    record_id TEXT PRIMARY KEY,
    topic TEXT NOT NULL,
    category TEXT NOT NULL,
    version INTEGER NOT NULL,
    source_url TEXT NOT NULL,
    source_title TEXT NOT NULL,
    source_type TEXT NOT NULL,
    publication_date TEXT,
    retrieval_date TEXT NOT NULL,
    last_verified_date TEXT NOT NULL,
    expires_at TEXT,
    confidence REAL NOT NULL,
    content_summary TEXT NOT NULL,
    related_technologies TEXT NOT NULL,
    workspace_id TEXT NOT NULL DEFAULT 'default',
    content_hash TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS knowledge_history (
    history_id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    source_url TEXT NOT NULL,
    source_title TEXT NOT NULL,
    source_type TEXT NOT NULL,
    confidence REAL NOT NULL,
    content_summary TEXT NOT NULL,
    related_technologies TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS capability_gaps (
    gap_id TEXT PRIMARY KEY,
    problem_description TEXT NOT NULL,
    existing_implementation TEXT NOT NULL,
    proposed_solution TEXT NOT NULL,
    expected_benefits TEXT NOT NULL,
    affected_modules TEXT NOT NULL,
    dependencies TEXT NOT NULL,
    risk_level TEXT NOT NULL,
    compatibility_impact TEXT NOT NULL,
    complexity TEXT NOT NULL,
    testing_requirements TEXT NOT NULL,
    rollback_strategy TEXT NOT NULL,
    priority_score REAL NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS update_proposals (
    proposal_id TEXT PRIMARY KEY,
    update_level INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    target_module TEXT NOT NULL,
    status TEXT NOT NULL,
    approver TEXT,
    approval_digest TEXT,
    rollback_ref TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_reports (
    report_id TEXT PRIMARY KEY,
    report_date TEXT NOT NULL,
    generated_at TEXT NOT NULL,
    report_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback_events (
    event_id TEXT PRIMARY KEY,
    agent_id TEXT NOT NULL,
    task_id TEXT NOT NULL,
    success INTEGER NOT NULL,
    latency_ms REAL NOT NULL,
    token_count INTEGER NOT NULL,
    error_type TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scheduler_locks (
    lock_name TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    acquired_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scan_history (
    scan_id TEXT PRIMARY KEY,
    scan_type TEXT NOT NULL,
    status TEXT NOT NULL,
    sources_queried INTEGER NOT NULL,
    discoveries_found INTEGER NOT NULL,
    errors_json TEXT NOT NULL,
    started_at TEXT NOT NULL,
    completed_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evolution_events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    source TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


class EvolutionStore:
    """Thread-safe SQLite persistence layer for the Evolution Engine."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(str(self.db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)

    def emit_event(self, event_type: str, source: str, payload: Dict[str, Any]) -> str:
        event_id = f"evt-{uuid.uuid4().hex[:10]}"
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO evolution_events (event_id, event_type, source, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (event_id, event_type, source, json.dumps(payload, default=str), now),
            )
        return event_id

    def list_events(self, since_seq: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT seq, event_id, event_type, source, payload_json, created_at
                FROM evolution_events
                WHERE seq > ?
                ORDER BY seq DESC
                LIMIT ?
                """,
                (since_seq, limit),
            ).fetchall()
        out = []
        for r in reversed(rows):
            out.append({
                "seq": r["seq"],
                "event_id": r["event_id"],
                "event_type": r["event_type"],
                "source": r["source"],
                "payload": json.loads(r["payload_json"]),
                "created_at": r["created_at"],
            })
        return out

    def try_acquire_lock(self, lock_name: str, owner_id: str, ttl_seconds: int = 120) -> bool:
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()
        from datetime import timedelta
        expires = (now_dt + timedelta(seconds=ttl_seconds)).isoformat()
        with self.connect() as conn:
            row = conn.execute(
                "SELECT owner_id, expires_at FROM scheduler_locks WHERE lock_name = ?",
                (lock_name,),
            ).fetchone()
            if row and row["expires_at"] > now and row["owner_id"] != owner_id:
                return False
            conn.execute(
                """
                INSERT INTO scheduler_locks (lock_name, owner_id, acquired_at, expires_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(lock_name) DO UPDATE SET
                    owner_id = excluded.owner_id,
                    acquired_at = excluded.acquired_at,
                    expires_at = excluded.expires_at
                """,
                (lock_name, owner_id, now, expires),
            )
            return True

    def release_lock(self, lock_name: str, owner_id: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "DELETE FROM scheduler_locks WHERE lock_name = ? AND owner_id = ?",
                (lock_name, owner_id),
            )

    @staticmethod
    def compute_hash(*parts: str) -> str:
        h = hashlib.sha256()
        for p in parts:
            h.update(str(p).encode("utf-8"))
            h.update(b"|")
        return h.hexdigest()
