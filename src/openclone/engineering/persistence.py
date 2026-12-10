"""SQLite relational persistence layer for OpenClone Engineering Intelligence System."""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


SCHEMA_V1 = """
CREATE TABLE IF NOT EXISTS ei_schema_migrations (
    version INTEGER PRIMARY KEY,
    description TEXT NOT NULL,
    applied_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS ei_departments (
    department_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tier TEXT NOT NULL,
    version TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ei_roles (
    role_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    department_id TEXT NOT NULL,
    domain TEXT NOT NULL,
    version TEXT NOT NULL,
    payload TEXT NOT NULL,
    FOREIGN KEY (department_id) REFERENCES ei_departments(department_id)
);

CREATE TABLE IF NOT EXISTS ei_skills (
    skill_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    proficiency TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0,
    version TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ei_technologies (
    tech_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    version_info TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ei_tools (
    tool_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    entity_kind TEXT NOT NULL,
    integration_status TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ei_agents (
    agent_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    department TEXT NOT NULL,
    tier TEXT NOT NULL,
    payload TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ei_graph_edges (
    edge_id TEXT PRIMARY KEY,
    source_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    relation TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    version TEXT NOT NULL,
    metadata TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ei_capability_evidence (
    evidence_id TEXT PRIMARY KEY,
    subject_type TEXT NOT NULL,
    subject_id TEXT NOT NULL,
    status TEXT NOT NULL,
    evidence_detail TEXT NOT NULL,
    recorded_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS ei_audit_history (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    payload TEXT NOT NULL,
    recorded_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_roles_dept ON ei_roles(department_id);
CREATE INDEX IF NOT EXISTS idx_edges_src ON ei_graph_edges(source_id, relation);
CREATE INDEX IF NOT EXISTS idx_edges_tgt ON ei_graph_edges(target_id, relation);
CREATE INDEX IF NOT EXISTS idx_evidence_subj ON ei_capability_evidence(subject_type, subject_id);
"""


class EngineeringIntelligenceStore:
    """Relational SQLite store persisting Engineering Departments, Roles, Skills, Tech, Tools, Edges & Evidence."""

    def __init__(self, db_path: Optional[Path] = None):
        if db_path is None:
            base = Path.cwd() / ".openclone"
            base.mkdir(parents=True, exist_ok=True)
            db_path = base / "engineering_intelligence.db"
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.apply_migrations()

    def apply_migrations(self) -> int:
        self.conn.executescript(SCHEMA_V1)
        cur = self.conn.execute("SELECT MAX(version) FROM ei_schema_migrations").fetchone()
        current_ver = int(cur[0] or 0)
        if current_ver < 1:
            self.conn.execute(
                "INSERT INTO ei_schema_migrations(version, description, applied_at) VALUES (?, ?, ?)",
                (1, "Initial relational Engineering Intelligence schema", time.time()),
            )
            self.conn.commit()
            return 1
        return current_ver

    def rollback_last_migration(self) -> int:
        """Cleanly roll back the schema to empty baseline when requested by migration rollback tests."""
        tables = [
            "ei_audit_history",
            "ei_capability_evidence",
            "ei_graph_edges",
            "ei_agents",
            "ei_tools",
            "ei_technologies",
            "ei_skills",
            "ei_roles",
            "ei_departments",
        ]
        for tbl in tables:
            self.conn.execute(f"DROP TABLE IF EXISTS {tbl}")
        self.conn.execute("DELETE FROM ei_schema_migrations WHERE version >= 1")
        self.conn.commit()
        return 0

    def seed_snapshot(
        self,
        departments: List[Dict[str, Any]],
        roles: List[Dict[str, Any]],
        skills: List[Dict[str, Any]],
        technologies: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        agents: List[Dict[str, Any]],
        edges: List[Dict[str, Any]],
    ) -> Dict[str, int]:
        """Seed or refresh persisted entities transactionally."""
        with self.conn:
            for d in departments:
                self.conn.execute(
                    "INSERT OR REPLACE INTO ei_departments(department_id, name, tier, version, payload) VALUES (?,?,?,?,?)",
                    (d["department_id"], d["name"], d["tier"], d.get("version", "2.2.0"), json.dumps(d)),
                )
            known_depts = {d["department_id"] for d in departments}
            fallback_dept = next(iter(known_depts), "software-architecture")
            for r in roles:
                dept_id = r.get("department_id", fallback_dept)
                if dept_id not in known_depts:
                    dept_id = fallback_dept
                self.conn.execute(
                    "INSERT OR REPLACE INTO ei_roles(role_id, name, department_id, domain, version, payload) VALUES (?,?,?,?,?,?)",
                    (r["role_id"], r["name"], dept_id, r["domain"], r.get("version", "2.2.0"), json.dumps(r)),
                )
            for s in skills:
                self.conn.execute(
                    "INSERT OR REPLACE INTO ei_skills(skill_id, name, category, proficiency, verified, version, payload) VALUES (?,?,?,?,?,?,?)",
                    (
                        s["skill_id"],
                        s["name"],
                        s["category"],
                        s.get("declared_proficiency", "INTERMEDIATE"),
                        1 if s.get("verified") else 0,
                        s.get("version", "2.2.0"),
                        json.dumps(s),
                    ),
                )
            for t in technologies:
                self.conn.execute(
                    "INSERT OR REPLACE INTO ei_technologies(tech_id, name, category, version_info, payload) VALUES (?,?,?,?,?)",
                    (t["tech_id"], t["name"], t["category"], t.get("version_info", "current-lts"), json.dumps(t)),
                )
            for tl in tools:
                self.conn.execute(
                    "INSERT OR REPLACE INTO ei_tools(tool_id, name, category, entity_kind, integration_status, payload) VALUES (?,?,?,?,?,?)",
                    (
                        tl["tool_id"],
                        tl["name"],
                        tl["category"],
                        tl.get("entity_kind", "developer_tool"),
                        tl.get("integration_status", "CONFIGURED"),
                        json.dumps(tl),
                    ),
                )
            for a in agents:
                self.conn.execute(
                    "INSERT OR REPLACE INTO ei_agents(agent_id, name, department, tier, payload) VALUES (?,?,?,?,?)",
                    (a["id"], a["name"], a["department"], a["tier"], json.dumps(a)),
                )
            for e in edges:
                self.conn.execute(
                    "INSERT OR REPLACE INTO ei_graph_edges(edge_id, source_type, source_id, relation, target_type, target_id, version, metadata) VALUES (?,?,?,?,?,?,?,?)",
                    (
                        e["edge_id"],
                        e["source_type"],
                        e["source_id"],
                        e["relation"],
                        e["target_type"],
                        e["target_id"],
                        e.get("version", "2.2.0"),
                        json.dumps(e.get("metadata", {})),
                    ),
                )
        return {
            "departments": len(departments),
            "roles": len(roles),
            "skills": len(skills),
            "technologies": len(technologies),
            "tools": len(tools),
            "agents": len(agents),
            "edges": len(edges),
        }

    def record_evidence(self, evidence_id: str, subject_type: str, subject_id: str, status: str, detail: str) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO ei_capability_evidence(evidence_id, subject_type, subject_id, status, evidence_detail, recorded_at) VALUES (?,?,?,?,?,?)",
                (evidence_id, subject_type, subject_id, status, detail, time.time()),
            )

    def record_audit(self, actor: str, action: str, entity_type: str, entity_id: str, payload: Dict[str, Any]) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO ei_audit_history(actor, action, entity_type, entity_id, payload, recorded_at) VALUES (?,?,?,?,?,?)",
                (actor, action, entity_type, entity_id, json.dumps(payload), time.time()),
            )

    def counts(self) -> Dict[str, int]:
        out = {}
        for tbl in ("ei_departments", "ei_roles", "ei_skills", "ei_technologies", "ei_tools", "ei_agents", "ei_graph_edges", "ei_capability_evidence"):
            out[tbl] = int(self.conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
        return out

    def close(self) -> None:
        self.conn.close()
