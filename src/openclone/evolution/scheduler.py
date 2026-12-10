"""Persistent Background Evolution Scheduler with SQLite Distributed Locks (Phase 16)."""
from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import threading
import time
import uuid
from typing import Any, Callable, Dict, Optional

from src.openclone.evolution.store import EvolutionStore


@dataclass
class ScheduleConfig:
    continuous_seconds: float = 30.0
    feed_check_seconds: float = 3600.0
    daily_seconds: float = 86400.0
    weekly_seconds: float = 604800.0
    monthly_seconds: float = 2592000.0


class EvolutionScheduler:
    """Background worker scheduler independent of browser/UI connections."""

    def __init__(
        self,
        store: EvolutionStore,
        scan_callback: Callable[[str], Dict[str, Any]],
        config: Optional[ScheduleConfig] = None,
    ):
        self.store = store
        self.scan_callback = scan_callback
        self.config = config or ScheduleConfig()
        self.owner_id = f"sched-{uuid.uuid4().hex[:8]}"
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._last_run: Dict[str, float] = {}
        self.runs_completed = 0

    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, poll_interval_seconds: float = 0.25) -> None:
        if self.is_running():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop,
            args=(poll_interval_seconds,),
            name="openclone-evolution-scheduler",
            daemon=True,
        )
        self._thread.start()
        self.store.emit_event("SCHEDULER_STARTED", "EvolutionScheduler", {"owner_id": self.owner_id})

    def stop(self, timeout: float = 3.0) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)
        self.store.release_lock("evolution_scan", self.owner_id)
        self.store.emit_event("SCHEDULER_STOPPED", "EvolutionScheduler", {"owner_id": self.owner_id})

    def trigger_once(self, scan_type: str = "daily") -> Dict[str, Any]:
        if not self.store.try_acquire_lock("evolution_scan", self.owner_id, ttl_seconds=60):
            return {"status": "SKIPPED_LOCKED", "scan_type": scan_type}
        try:
            res = self.scan_callback(scan_type)
            self._last_run[scan_type] = time.monotonic()
            self.runs_completed += 1
            return res
        finally:
            self.store.release_lock("evolution_scan", self.owner_id)

    def _run_loop(self, poll_interval_seconds: float) -> None:
        while not self._stop_event.is_set():
            now = time.monotonic()
            intervals = {
                "continuous": self.config.continuous_seconds,
                "feed_check": self.config.feed_check_seconds,
                "daily": self.config.daily_seconds,
                "weekly": self.config.weekly_seconds,
                "monthly": self.config.monthly_seconds,
            }
            for scan_type, interval in intervals.items():
                if self._stop_event.is_set():
                    break
                last = self._last_run.get(scan_type)
                if last is None or (now - last) >= interval:
                    self.trigger_once(scan_type)
            self._stop_event.wait(poll_interval_seconds)

    def get_status(self) -> Dict[str, Any]:
        return {
            "running": self.is_running(),
            "owner_id": self.owner_id,
            "runs_completed": self.runs_completed,
            "config": asdict(self.config),
            "last_run_monotonic": dict(self._last_run),
        }
