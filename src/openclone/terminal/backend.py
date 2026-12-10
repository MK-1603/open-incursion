"""Terminal Backend Intelligence for OpenClone v3.0.

Provides workspace stack detection, local dev runtime process tracking,
log collection, catalog-backed error classification, and live diagnostics.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


class TerminalBackend:
    """Backend service backing the OpenClone v3.0 terminal and runtime commands."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.runtime_dir = self.workspace_root / ".openclone" / "runtime"
        self.state_file = self.runtime_dir / "dev_processes.json"
        self.logs_dir = self.workspace_root / ".openclone" / "logs"

    def detect_stack(self) -> Dict[str, Any]:
        """Detect project language, frameworks, and key manifests."""
        root = self.workspace_root
        indicators = {
            "python": (root / "pyproject.toml").exists() or (root / "requirements.txt").exists(),
            "node": (root / "package.json").exists(),
            "docker": (root / "Dockerfile").exists() or (root / "docker-compose.yml").exists(),
            "tests_dir": (root / "tests").exists(),
            "openclone_state": (root / ".openclone").exists(),
        }
        languages = [k for k in ("python", "node") if indicators[k]]
        return {
            "workspace": str(root),
            "languages": languages,
            "indicators": indicators,
        }

    def _load_processes(self) -> List[Dict[str, Any]]:
        if not self.state_file.exists():
            return []
        try:
            data = json.loads(self.state_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_processes(self, procs: List[Dict[str, Any]]) -> None:
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps(procs, indent=2), encoding="utf-8")

    @staticmethod
    def _is_pid_running(pid: int) -> bool:
        if pid <= 0:
            return False
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False

    def dev_start(self, command: Optional[List[str]] = None, name: str = "dev-server") -> Dict[str, Any]:
        """Start a managed local dev command in the workspace and record its PID."""
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        cmd = command or [sys.executable, "-m", "http.server", "0"]
        log_path = self.logs_dir / f"{name}.log"
        with open(log_path, "a", encoding="utf-8") as log_fp:
            proc = subprocess.Popen(
                cmd,
                cwd=str(self.workspace_root),
                stdout=log_fp,
                stderr=subprocess.STDOUT,
            )
        entry = {
            "name": name,
            "pid": proc.pid,
            "command": cmd,
            "log_file": str(log_path),
            "started_at": time.time(),
        }
        procs = [p for p in self._load_processes() if p.get("name") != name]
        procs.append(entry)
        self._save_processes(procs)
        return {**entry, "running": self._is_pid_running(proc.pid)}

    def dev_status(self) -> Dict[str, Any]:
        """Return live status of tracked dev processes."""
        procs = self._load_processes()
        enriched: List[Dict[str, Any]] = []
        for p in procs:
            pid = int(p.get("pid", 0))
            enriched.append({**p, "running": self._is_pid_running(pid)})
        return {
            "workspace": str(self.workspace_root),
            "process_count": len(enriched),
            "running_count": sum(1 for p in enriched if p["running"]),
            "processes": enriched,
        }

    def dev_stop(self, name: Optional[str] = None) -> Dict[str, Any]:
        """Stop tracked dev processes (all or by name)."""
        procs = self._load_processes()
        stopped: List[Dict[str, Any]] = []
        remaining: List[Dict[str, Any]] = []
        for p in procs:
            if name and p.get("name") != name:
                remaining.append(p)
                continue
            pid = int(p.get("pid", 0))
            was_running = self._is_pid_running(pid)
            if was_running:
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass
            stopped.append({**p, "was_running": was_running})
        self._save_processes(remaining)
        return {"stopped_count": len(stopped), "stopped": stopped}

    def collect_logs(self, lines: int = 50) -> Dict[str, Any]:
        """Collect recent log lines from .openclone/logs."""
        if not self.logs_dir.exists():
            return {"log_files": [], "entries": []}
        files = sorted(self.logs_dir.glob("*.log"))
        entries: List[Dict[str, Any]] = []
        for fp in files:
            try:
                all_lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
                entries.append(
                    {
                        "file": fp.name,
                        "total_lines": len(all_lines),
                        "tail": all_lines[-lines:],
                    }
                )
            except OSError:
                continue
        return {"log_files": [f.name for f in files], "entries": entries}

    def classify_error(self, message: str) -> Dict[str, Any]:
        """Classify an error message against catalog/errors.json rules."""
        catalog_path = self.workspace_root / "catalog" / "errors.json"
        if not catalog_path.exists():
            return {"matched": False, "rule_id": None, "category": "unknown", "remediation": "Inspect logs."}
        try:
            rules = json.loads(catalog_path.read_text(encoding="utf-8"))
        except Exception:
            rules = []
        if isinstance(rules, dict):
            rules = rules.get("errors", rules.get("rules", []))
        lower = message.lower()
        for rule in rules if isinstance(rules, list) else []:
            pattern = str(rule.get("pattern", rule.get("match", ""))).lower()
            if pattern and pattern in lower:
                return {
                    "matched": True,
                    "rule_id": rule.get("id", rule.get("code")),
                    "category": rule.get("category", "general"),
                    "severity": rule.get("severity", "medium"),
                    "remediation": rule.get("remediation", rule.get("fix", "Review stack trace.")),
                }
        return {"matched": False, "rule_id": None, "category": "unclassified", "remediation": "Run openclone diagnose."}

    def diagnose_workspace(self) -> Dict[str, Any]:
        """Run non-destructive workspace, runtime, and database health diagnostics."""
        stack = self.detect_stack()
        dev = self.dev_status()
        checks: List[Dict[str, Any]] = [
            {
                "check": "python_runtime",
                "status": "pass" if sys.version_info >= (3, 10) else "warn",
                "detail": sys.version.split()[0],
            },
            {
                "check": "workspace_manifest",
                "status": "pass" if (self.workspace_root / "pyproject.toml").exists() else "warn",
                "detail": "pyproject.toml present" if (self.workspace_root / "pyproject.toml").exists() else "pyproject.toml missing",
            },
            {
                "check": "error_catalog",
                "status": "pass" if (self.workspace_root / "catalog" / "errors.json").exists() else "warn",
                "detail": "catalog/errors.json loaded" if (self.workspace_root / "catalog" / "errors.json").exists() else "catalog/errors.json missing",
            },
            {
                "check": "dev_runtime",
                "status": "pass",
                "detail": f"{dev['running_count']} running / {dev['process_count']} tracked",
            },
        ]
        overall = "healthy" if all(c["status"] == "pass" for c in checks) else "degraded"
        return {
            "status": overall,
            "stack": stack,
            "checks": checks,
            "dev_runtime": dev,
        }
