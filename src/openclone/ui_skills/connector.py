"""UI Skills Registry Connector (Phase 1: MCP + Published CLI + HTTP Registry).

Connects to https://www.ui-skills.com/mcp (list_skills, get_skill) and
`npx ui-skills` CLI without fabricating connectivity or upstream versions.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
import json
import shutil
import subprocess
from typing import Any, Callable, Dict, List, Optional
import urllib.error
import urllib.request


UI_SKILLS_BASE_URL = "https://www.ui-skills.com"
UI_SKILLS_MCP_URL = "https://www.ui-skills.com/mcp"
UI_SKILLS_REGISTRY_URL = "https://www.ui-skills.com/skills"


@dataclass
class RegistryHealth:
    endpoint: str
    available: bool
    checked_at: str
    cli_available: bool
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class UISkillsRegistryConnector:
    """Connects to ui-skills.com MCP endpoint and `npx ui-skills` CLI."""

    def __init__(
        self,
        mcp_url: str = UI_SKILLS_MCP_URL,
        timeout_seconds: float = 5.0,
        mcp_transport: Optional[Callable[[str, Dict[str, Any]], Dict[str, Any]]] = None,
        cli_runner: Optional[Callable[[List[str]], subprocess.CompletedProcess]] = None,
    ):
        self.mcp_url = mcp_url
        self.timeout_seconds = timeout_seconds
        self._mcp_transport = mcp_transport
        self._cli_runner = cli_runner
        self.last_health: Optional[RegistryHealth] = None

    def _call_mcp(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments or {}},
        }
        if self._mcp_transport:
            return self._mcp_transport(tool_name, arguments or {})

        req = urllib.request.Request(
            self.mcp_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "OpenClone-UISkills-Connector/1.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)

    def _run_cli(self, args: List[str]) -> Dict[str, Any]:
        cmd = ["npx", "ui-skills", *args]
        if self._cli_runner:
            res = self._cli_runner(cmd)
        else:
            npx_path = shutil.which("npx")
            if not npx_path:
                return {"available": False, "returncode": 127, "stdout": "", "stderr": "npx not found on PATH"}
            res = subprocess.run(
                [npx_path, "ui-skills", *args],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        return {
            "available": res.returncode == 0,
            "returncode": res.returncode,
            "stdout": res.stdout,
            "stderr": res.stderr,
        }

    def check_health(self) -> RegistryHealth:
        """Verify live MCP endpoint & `npx` CLI availability honestly."""
        cli_ok = bool(self._cli_runner) or bool(shutil.which("npx"))
        now = datetime.now(timezone.utc).isoformat()
        try:
            self._call_mcp("list_skills", {})
            health = RegistryHealth(
                endpoint=self.mcp_url,
                available=True,
                checked_at=now,
                cli_available=cli_ok,
            )
        except Exception as exc:
            health = RegistryHealth(
                endpoint=self.mcp_url,
                available=False,
                checked_at=now,
                cli_available=cli_ok,
                error=str(exc),
            )
        self.last_health = health
        return health

    def cli_categories(self) -> Dict[str, Any]:
        """Run `npx ui-skills categories`."""
        return self._run_cli(["categories"])

    def cli_list(self, category: Optional[str] = None) -> Dict[str, Any]:
        """Run `npx ui-skills list` (optionally filtered by category)."""
        args = ["list", "--category", category] if category else ["list"]
        return self._run_cli(args)

    def cli_get(self, skill_name: str) -> Dict[str, Any]:
        """Run `npx ui-skills get <skill-name>`."""
        return self._run_cli(["get", skill_name])

    def list_skills(self, category: Optional[str] = None) -> Dict[str, Any]:
        """Call MCP `list_skills` (with optional category filter)."""
        args: Dict[str, Any] = {}
        if category:
            args["category"] = category
        try:
            resp = self._call_mcp("list_skills", args)
            skills = resp.get("result", {}).get("skills", resp.get("skills", []))
            return {"ok": True, "skills": skills, "source": self.mcp_url}
        except Exception as exc:
            return {"ok": False, "skills": [], "error": str(exc), "source": self.mcp_url}

    def get_skill(self, skill_id: str) -> Dict[str, Any]:
        """Call MCP `get_skill` for a specific skill ID."""
        if not skill_id or not skill_id.strip():
            return {"ok": False, "skill": None, "error": "skill_id is required"}
        try:
            resp = self._call_mcp("get_skill", {"skill_id": skill_id})
            skill = resp.get("result", {}).get("skill", resp.get("skill"))
            if not skill:
                return {"ok": False, "skill": None, "error": f"Skill '{skill_id}' not found in registry"}
            return {"ok": True, "skill": skill, "source": self.mcp_url}
        except Exception as exc:
            return {"ok": False, "skill": None, "error": str(exc), "source": self.mcp_url}

    def search_skills(self, query: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search skills retrieved from the registry by keyword & optional category."""
        res = self.list_skills(category=category)
        if not res["ok"]:
            return []
        q = query.lower().strip()
        return [
            s for s in res["skills"]
            if q in str(s.get("id", "")).lower()
            or q in str(s.get("name", "")).lower()
            or q in str(s.get("description", "")).lower()
        ]
