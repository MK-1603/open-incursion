"""Email, Cache, and Background Jobs Engines for OpenClone 3.1."""
from __future__ import annotations

import os
import time
import uuid
from typing import Any, Callable, Dict, List, Optional


class EmailService:
    PROVIDERS = ("resend", "smtp")

    @staticmethod
    def status() -> List[Dict[str, Any]]:
        return [
            {
                "id": "resend",
                "name": "Resend",
                "status": "CONFIGURED" if os.environ.get("RESEND_API_KEY", "").strip() else "NOT_CONFIGURED",
            },
            {
                "id": "smtp",
                "name": "SMTP",
                "status": "CONFIGURED" if os.environ.get("SMTP_HOST", "").strip() else "NOT_CONFIGURED",
            },
        ]


class CacheService:
    """In-memory dev cache + Upstash/Redis status inspection with TTL and rate-limiting."""

    def __init__(self) -> None:
        self._store: Dict[str, tuple[Any, Optional[float]]] = {}

    @staticmethod
    def status() -> List[Dict[str, Any]]:
        return [
            {
                "id": "upstash",
                "name": "Upstash Redis",
                "status": "CONFIGURED" if os.environ.get("UPSTASH_REDIS_REST_URL", "").strip() else "NOT_CONFIGURED",
            },
            {"id": "memory", "name": "In-Memory Development Cache", "status": "HEALTHY"},
        ]

    def set(self, key: str, value: Any, ttl_seconds: Optional[float] = None) -> None:
        exp = (time.time() + ttl_seconds) if ttl_seconds is not None else None
        self._store[key] = (value, exp)

    def get(self, key: str) -> Optional[Any]:
        item = self._store.get(key)
        if not item:
            return None
        val, exp = item
        if exp is not None and time.time() > exp:
            del self._store[key]
            return None
        return val

    def invalidate(self, key: str) -> bool:
        return self._store.pop(key, None) is not None

    def check_rate_limit(self, bucket: str, limit: int, window_seconds: float) -> bool:
        now = time.time()
        hits = [t for t in (self.get(f"rl:{bucket}") or []) if now - t < window_seconds]
        if len(hits) >= limit:
            self.set(f"rl:{bucket}", hits, ttl_seconds=window_seconds)
            return False
        hits.append(now)
        self.set(f"rl:{bucket}", hits, ttl_seconds=window_seconds)
        return True


class BackgroundJobManager:
    """Queue manager supporting idempotency, retries, dead-letter handling, and honest status."""

    PROVIDERS = ("inngest", "trigger.dev", "dev-queue")

    def __init__(self) -> None:
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._dead_letters: List[Dict[str, Any]] = []

    @staticmethod
    def status() -> List[Dict[str, Any]]:
        return [
            {"id": "inngest", "status": "CONFIGURED" if os.environ.get("INNGEST_EVENT_KEY", "").strip() else "NOT_CONFIGURED"},
            {"id": "trigger.dev", "status": "CONFIGURED" if os.environ.get("TRIGGER_SECRET_KEY", "").strip() else "NOT_CONFIGURED"},
            {"id": "dev-queue", "status": "HEALTHY"},
        ]

    def submit(self, name: str, idempotency_key: Optional[str] = None, max_retries: int = 2) -> Dict[str, Any]:
        if idempotency_key:
            for j in self._jobs.values():
                if j.get("idempotency_key") == idempotency_key:
                    return j
        jid = f"job-{uuid.uuid4().hex[:8]}"
        rec = {
            "job_id": jid,
            "name": name,
            "idempotency_key": idempotency_key,
            "status": "QUEUED",
            "attempts": 0,
            "max_retries": max_retries,
            "error": "",
        }
        self._jobs[jid] = rec
        return rec

    def run_job(self, job_id: str, fn: Callable[[], Any]) -> Dict[str, Any]:
        rec = self._jobs.get(job_id)
        if not rec:
            raise KeyError(f"Job '{job_id}' not found")
        while rec["attempts"] <= rec["max_retries"]:
            rec["attempts"] += 1
            rec["status"] = "RUNNING"
            try:
                out = fn()
                rec["status"] = "COMPLETED"
                rec["result"] = out
                return rec
            except Exception as exc:
                rec["error"] = str(exc)
        rec["status"] = "DEAD_LETTER"
        self._dead_letters.append(dict(rec))
        return rec
