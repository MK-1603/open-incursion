"""Knowledge Evolution Engine with versioning, provenance, freshness & rollback (Phase 9)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from typing import Any, Dict, List, Optional
import uuid

from src.openclone.evolution.store import EvolutionStore


class KnowledgeEvolutionEngine:
    """Maintains versioned, provenance-tracked knowledge records with rollback."""

    def __init__(self, store: EvolutionStore):
        self.store = store

    def upsert_knowledge(
        self,
        topic: str,
        category: str,
        source_url: str,
        source_title: str,
        source_type: str,
        content_summary: str,
        confidence: float = 0.85,
        publication_date: Optional[str] = None,
        related_technologies: Optional[List[str]] = None,
        ttl_days: int = 30,
        workspace_id: str = "default",
    ) -> Dict[str, Any]:
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()
        expires_at = (now_dt + timedelta(days=ttl_days)).isoformat()
        related = related_technologies or []
        content_hash = self.store.compute_hash(topic, category, content_summary, source_url)

        with self.store.connect() as conn:
            existing = conn.execute(
                "SELECT * FROM knowledge_records WHERE topic = ? AND workspace_id = ?",
                (topic, workspace_id),
            ).fetchone()

            if existing:
                if existing["content_hash"] == content_hash:
                    # Deduplicated: refresh verification timestamp only
                    conn.execute(
                        "UPDATE knowledge_records SET last_verified_date = ?, expires_at = ? WHERE record_id = ?",
                        (now, expires_at, existing["record_id"]),
                    )
                    return {"action": "DEDUPLICATED", "record_id": existing["record_id"], "version": existing["version"]}

                new_version = int(existing["version"]) + 1
                record_id = existing["record_id"]
                conn.execute(
                    """
                    UPDATE knowledge_records
                    SET category=?, version=?, source_url=?, source_title=?, source_type=?,
                        publication_date=?, retrieval_date=?, last_verified_date=?, expires_at=?,
                        confidence=?, content_summary=?, related_technologies=?, content_hash=?, updated_at=?
                    WHERE record_id=?
                    """,
                    (
                        category, new_version, source_url, source_title, source_type,
                        publication_date, now, now, expires_at,
                        confidence, content_summary, json.dumps(related), content_hash, now,
                        record_id,
                    ),
                )
            else:
                new_version = 1
                record_id = f"know-{uuid.uuid4().hex[:10]}"
                conn.execute(
                    """
                    INSERT INTO knowledge_records (
                        record_id, topic, category, version, source_url, source_title, source_type,
                        publication_date, retrieval_date, last_verified_date, expires_at,
                        confidence, content_summary, related_technologies, workspace_id, content_hash, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record_id, topic, category, new_version, source_url, source_title, source_type,
                        publication_date, now, now, expires_at,
                        confidence, content_summary, json.dumps(related), workspace_id, content_hash, now,
                    ),
                )

            conn.execute(
                """
                INSERT INTO knowledge_history (
                    history_id, record_id, version, source_url, source_title, source_type,
                    confidence, content_summary, related_technologies, content_hash, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"khist-{uuid.uuid4().hex[:10]}",
                    record_id,
                    new_version,
                    source_url,
                    source_title,
                    source_type,
                    confidence,
                    content_summary,
                    json.dumps(related),
                    content_hash,
                    now,
                ),
            )

        self.store.emit_event(
            "KNOWLEDGE_UPDATED",
            "KnowledgeEvolutionEngine",
            {"record_id": record_id, "topic": topic, "version": new_version},
        )
        return {"action": "UPDATED" if new_version > 1 else "CREATED", "record_id": record_id, "version": new_version}

    def rollback_knowledge(self, record_id: str, target_version: int) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        with self.store.connect() as conn:
            hist = conn.execute(
                "SELECT * FROM knowledge_history WHERE record_id = ? AND version = ?",
                (record_id, target_version),
            ).fetchone()
            if not hist:
                raise ValueError(f"Version {target_version} not found for record {record_id}")

            conn.execute(
                """
                UPDATE knowledge_records
                SET version=?, source_url=?, source_title=?, source_type=?,
                    confidence=?, content_summary=?, related_technologies=?, content_hash=?,
                    last_verified_date=?, updated_at=?
                WHERE record_id=?
                """,
                (
                    hist["version"],
                    hist["source_url"],
                    hist["source_title"],
                    hist["source_type"],
                    hist["confidence"],
                    hist["content_summary"],
                    hist["related_technologies"],
                    hist["content_hash"],
                    now,
                    now,
                    record_id,
                ),
            )
        self.store.emit_event(
            "KNOWLEDGE_ROLLED_BACK",
            "KnowledgeEvolutionEngine",
            {"record_id": record_id, "target_version": target_version},
        )
        return {"status": "ROLLED_BACK", "record_id": record_id, "version": target_version}

    def get_history(self, record_id: str) -> List[Dict[str, Any]]:
        with self.store.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM knowledge_history WHERE record_id = ? ORDER BY version ASC",
                (record_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def search(self, query: str, workspace_id: str = "default", limit: int = 20) -> List[Dict[str, Any]]:
        q = f"%{query.lower()}%"
        with self.store.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM knowledge_records
                WHERE workspace_id = ?
                  AND (LOWER(topic) LIKE ? OR LOWER(content_summary) LIKE ? OR LOWER(category) LIKE ?)
                ORDER BY confidence DESC, last_verified_date DESC
                LIMIT ?
                """,
                (workspace_id, q, q, q, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def list_stale_records(self, workspace_id: str = "default") -> List[Dict[str, Any]]:
        now = datetime.now(timezone.utc).isoformat()
        with self.store.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM knowledge_records WHERE workspace_id = ? AND expires_at < ?",
                (workspace_id, now),
            ).fetchall()
        return [dict(r) for r in rows]
