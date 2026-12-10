"""Database Intelligence Engine for OpenClone 3.1."""
from __future__ import annotations

import os
import shutil
import sqlite3
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class DatabaseProviderInfo:
    id: str
    name: str
    engine: str
    default_orm: str
    env_var: str
    supports_pooling: bool
    guided_setup_url: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class DatabaseProviderRegistry:
    PROVIDERS: Dict[str, DatabaseProviderInfo] = {
        "neon": DatabaseProviderInfo("neon", "Neon PostgreSQL", "postgresql", "drizzle", "DATABASE_URL", True, "https://neon.tech/docs"),
        "supabase": DatabaseProviderInfo("supabase", "Supabase PostgreSQL", "postgresql", "drizzle", "DATABASE_URL", True, "https://supabase.com/docs/guides/database"),
        "render": DatabaseProviderInfo("render", "Render PostgreSQL", "postgresql", "drizzle", "DATABASE_URL", True, "https://render.com/docs/databases"),
        "d1": DatabaseProviderInfo("d1", "Cloudflare D1", "sqlite", "drizzle", "CLOUDFLARE_API_TOKEN", False, "https://developers.cloudflare.com/d1/"),
        "turso": DatabaseProviderInfo("turso", "Turso (libSQL)", "sqlite", "drizzle", "TURSO_DATABASE_URL", False, "https://docs.turso.tech/"),
        "mongodb": DatabaseProviderInfo("mongodb", "MongoDB Atlas", "mongodb", "native", "MONGODB_URI", True, "https://www.mongodb.com/docs/atlas/"),
        "sqlite": DatabaseProviderInfo("sqlite", "SQLite (Local)", "sqlite", "drizzle", "SQLITE_PATH", False, "https://www.sqlite.org/docs.html"),
    }

    def list_all(self) -> List[Dict[str, Any]]:
        return [p.to_dict() for p in self.PROVIDERS.values()]

    def get(self, provider_id: str) -> Optional[DatabaseProviderInfo]:
        return self.PROVIDERS.get(provider_id.strip().lower())


class DatabaseAdapterRegistry:
    def __init__(self) -> None:
        self.providers = DatabaseProviderRegistry()


class DatabaseConnectionManager:
    def __init__(self, registry: Optional[DatabaseProviderRegistry] = None) -> None:
        self.registry = registry or DatabaseProviderRegistry()

    def status(self, provider: str = "neon") -> Dict[str, Any]:
        info = self.registry.get(provider)
        if not info:
            return {"provider": provider, "status": "UNAVAILABLE", "error": f"Unknown DB provider '{provider}'"}
        if info.id == "sqlite":
            return {"provider": "sqlite", "status": "CONFIGURED", "engine": "sqlite", "orm": info.default_orm}
        configured = bool(os.environ.get(info.env_var, "").strip())
        return {
            "provider": info.id,
            "name": info.name,
            "engine": info.engine,
            "orm": info.default_orm,
            "status": "CONFIGURED" if configured else "NOT_CONFIGURED",
            "env_var": info.env_var,
            "guided_setup": info.guided_setup_url,
        }


class DatabaseSchemaEngine:
    @staticmethod
    def recommend_default(requirements: str = "") -> Dict[str, Any]:
        low = requirements.lower()
        if "mongo" in low or "document" in low:
            return {"provider": "mongodb", "engine": "mongodb", "orm": "native", "validation": "zod", "pooling": True}
        if "local" in low or "embedded" in low:
            return {"provider": "sqlite", "engine": "sqlite", "orm": "drizzle", "validation": "zod", "pooling": False}
        return {"provider": "neon", "engine": "postgresql", "orm": "drizzle", "kit": "drizzle-kit", "validation": "zod", "pooling": True}


class ERDiagramGenerator:
    @staticmethod
    def generate_mermaid(tables: Dict[str, List[str]]) -> str:
        lines = ["erDiagram"]
        for tname, cols in tables.items():
            lines.append(f"    {tname} {{")
            for col in cols:
                lines.append(f"        string {col}")
            lines.append("    }")
        return "\n".join(lines)


class MigrationValidator:
    DESTRUCTIVE_SQL = ("DROP TABLE", "DROP COLUMN", "TRUNCATE", "DELETE FROM")

    def validate_sql(self, sql: str, *, environment: str = "development", approved: bool = False) -> Dict[str, Any]:
        upper = sql.upper()
        destructive = [kw for kw in self.DESTRUCTIVE_SQL if kw in upper]
        if destructive and environment == "production" and not approved:
            return {
                "valid": False,
                "blocked": True,
                "destructive_operations": destructive,
                "reason": "APPROVAL REQUIRED: Destructive production migration requires approved=True.",
            }
        return {"valid": True, "blocked": False, "destructive_operations": destructive}


class MigrationEngine:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.validator = MigrationValidator()

    def apply_sqlite_migration(self, migration_id: str, sql: str, *, environment: str = "development", approved: bool = False) -> Dict[str, Any]:
        val = self.validator.validate_sql(sql, environment=environment, approved=approved)
        if not val["valid"]:
            return {"ok": False, **val}
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS _openclone_migrations (id TEXT PRIMARY KEY, applied_at REAL)")
            existing = conn.execute("SELECT 1 FROM _openclone_migrations WHERE id = ?", (migration_id,)).fetchone()
            if existing:
                return {"ok": True, "already_applied": True, "migration_id": migration_id}
            conn.executescript(sql)
            conn.execute("INSERT INTO _openclone_migrations (id, applied_at) VALUES (?, ?)", (migration_id, time.time()))
            conn.commit()
        return {"ok": True, "applied": True, "migration_id": migration_id}


class SeedDataManager:
    @staticmethod
    def seed_sqlite(db_path: Path, sql: str) -> Dict[str, Any]:
        with sqlite3.connect(db_path) as conn:
            conn.executescript(sql)
            conn.commit()
        return {"ok": True, "db_path": str(db_path)}


class QueryAnalyzer:
    @staticmethod
    def analyze_sql(sql: str) -> Dict[str, Any]:
        warnings: List[str] = []
        up = sql.upper()
        if "SELECT *" in up:
            warnings.append("Avoid SELECT *; project explicit columns.")
        if "UPDATE " in up and "WHERE " not in up:
            warnings.append("UPDATE without WHERE clause affects all rows.")
        return {"warnings": warnings, "safe": len(warnings) == 0}


class IndexAnalyzer:
    @staticmethod
    def suggest_indexes(foreign_keys: List[str]) -> List[str]:
        return [f"CREATE INDEX IF NOT EXISTS idx_{fk} ON table({fk});" for fk in foreign_keys]


class ConnectionPoolManager:
    @staticmethod
    def recommended_config(provider: str = "neon") -> Dict[str, Any]:
        return {"provider": provider, "min": 2, "max": 10, "idle_timeout_ms": 30000, "ssl": provider != "sqlite"}


class BackupManager:
    @staticmethod
    def backup_sqlite(db_path: Path, backup_dir: Path) -> Dict[str, Any]:
        if not db_path.exists():
            return {"ok": False, "error": f"Database not found: {db_path}"}
        backup_dir.mkdir(parents=True, exist_ok=True)
        dest = backup_dir / f"{db_path.stem}-{int(time.time())}.bak.sqlite"
        shutil.copy2(db_path, dest)
        return {"ok": True, "backup_path": str(dest)}


class RecoveryManager:
    @staticmethod
    def restore_sqlite(backup_path: Path, target_db: Path, *, approved: bool = False) -> Dict[str, Any]:
        if not approved:
            return {"ok": False, "blocked": True, "reason": "APPROVAL REQUIRED: Restore overwrites target database."}
        if not backup_path.exists():
            return {"ok": False, "error": f"Backup not found: {backup_path}"}
        target_db.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(backup_path, target_db)
        return {"ok": True, "restored_to": str(target_db)}


class DatabaseSecurityAuditor:
    @staticmethod
    def audit(connection_url_or_env: str = "") -> Dict[str, Any]:
        issues: List[str] = []
        if "sslmode=disable" in connection_url_or_env.lower():
            issues.append("SSL is disabled on database connection.")
        return {"secure": len(issues) == 0, "issues": issues}


class DatabaseHealthMonitor:
    @staticmethod
    def check_sqlite(db_path: Path) -> Dict[str, Any]:
        if not db_path.exists():
            return {"status": "NOT_CONFIGURED", "db_path": str(db_path)}
        try:
            with sqlite3.connect(db_path) as conn:
                conn.execute("SELECT 1").fetchone()
            return {"status": "HEALTHY", "db_path": str(db_path)}
        except Exception as exc:
            return {"status": "UNAVAILABLE", "error": str(exc)}


def generate_database_docs(output_dir: Path, project_name: str, provider: str = "neon") -> Dict[str, Any]:
    out = output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    docs = {
        "DATABASE_ARCHITECTURE.md": f"# Database Architecture — {project_name}\n\nProvider: `{provider}` | ORM: Drizzle + Zod\n",
        "DATABASE_SCHEMA.md": f"# Database Schema — {project_name}\n\nDefined with Drizzle ORM (`pgTable` / `sqliteTable`) and Zod validation.\n",
        "ER_DIAGRAM.md": "# ER Diagram\n\n```mermaid\n" + ERDiagramGenerator.generate_mermaid({"users": ["id", "email"], "sessions": ["id", "user_id"]}) + "\n```\n",
        "DATABASE_MIGRATIONS.md": "# Database Migrations\n\nManaged with Drizzle Kit; destructive production migrations require explicit approval.\n",
        "INDEX_STRATEGY.md": "# Index Strategy\n\nIndex all foreign keys, tenant IDs, and lookup columns.\n",
        "QUERY_OPTIMIZATION.md": "# Query Optimization\n\nAvoid `SELECT *`, bound pagination limits, and use pooled connections.\n",
        "DATABASE_SECURITY.md": "# Database Security\n\nEnforce TLS/SSL, least-privilege roles, parameterized queries, and zero plaintext credentials.\n",
        "BACKUP_AND_RECOVERY.md": "# Backup and Recovery\n\nAutomated snapshots + verified restore drills before production migrations.\n",
        "SEED_STRATEGY.md": "# Seed Strategy\n\nIdempotent development seeds with zero production secret fixtures.\n",
    }
    written = []
    for name, body in docs.items():
        fp = out / name
        fp.write_text(body, encoding="utf-8")
        written.append(str(fp))
    return {"output_dir": str(out), "files_written": len(written), "files": written}
