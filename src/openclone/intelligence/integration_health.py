"""Real Integration Health checks for AI Providers, MCP Servers, and Plugins."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


class ProviderHealthStatus(str, Enum):
    NOT_CONFIGURED = "NOT_CONFIGURED"
    CONFIGURED = "CONFIGURED"
    CONNECTED = "CONNECTED"
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    AUTH_FAILED = "AUTH_FAILED"
    UNAVAILABLE = "UNAVAILABLE"


class IntegrationHealthService:
    """Checks real configuration, connectivity, and manifest/schema validity without leaking secrets."""

    PROVIDERS = (
        {
            "id": "openai",
            "name": "OpenAI",
            "env_var": "OPENAI_API_KEY",
            "probe_url": "https://api.openai.com/v1/models",
            "auth_header": "Authorization",
            "auth_prefix": "Bearer ",
        },
        {
            "id": "anthropic",
            "name": "Anthropic",
            "env_var": "ANTHROPIC_API_KEY",
            "probe_url": "https://api.anthropic.com/v1/models",
            "auth_header": "x-api-key",
            "auth_prefix": "",
        },
        {
            "id": "gemini",
            "name": "Gemini",
            "env_var": "GEMINI_API_KEY",
            "probe_url": "https://generativelanguage.googleapis.com/v1beta/models",
            "auth_header": "x-goog-api-key",
            "auth_prefix": "",
        },
        {
            "id": "ollama",
            "name": "Ollama",
            "env_var": "OLLAMA_HOST",
            "probe_url": None,  # derived from OLLAMA_HOST
            "auth_header": None,
            "auth_prefix": "",
        },
    )

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        http_get: Optional[Callable[[str, Dict[str, str], float], Dict[str, Any]]] = None,
    ) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self._http_get = http_get or self._default_http_get

    @staticmethod
    def _default_http_get(url: str, headers: Dict[str, str], timeout: float) -> Dict[str, Any]:
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return {"status_code": resp.status, "body": body}
        except urllib.error.HTTPError as exc:
            return {"status_code": exc.code, "error": f"HTTP {exc.code}"}
        except Exception as exc:
            return {"status_code": 0, "error": str(exc)}

    def check_providers(self, probe: bool = False, timeout: float = 3.0) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        for spec in self.PROVIDERS:
            val = os.environ.get(spec["env_var"], "").strip()
            if not val:
                results.append(
                    {
                        "id": spec["id"],
                        "name": spec["name"],
                        "env_var": spec["env_var"],
                        "status": ProviderHealthStatus.NOT_CONFIGURED.value,
                        "models": [],
                        "detail": f"Set {spec['env_var']} to enable {spec['name']}.",
                    }
                )
                continue

            if not probe:
                results.append(
                    {
                        "id": spec["id"],
                        "name": spec["name"],
                        "env_var": spec["env_var"],
                        "status": ProviderHealthStatus.CONFIGURED.value,
                        "models": [],
                        "detail": f"{spec['env_var']} is set (run with --probe to verify connectivity).",
                    }
                )
                continue

            url = spec["probe_url"] or f"{val.rstrip('/')}/api/tags"
            headers: Dict[str, str] = {}
            if spec["auth_header"]:
                headers[spec["auth_header"]] = f"{spec['auth_prefix']}{val}"

            resp = self._http_get(url, headers, timeout)
            code = int(resp.get("status_code", 0))
            if 200 <= code < 300:
                models: List[str] = []
                try:
                    parsed = json.loads(resp.get("body", "{}"))
                    if isinstance(parsed.get("data"), list):
                        models = [m.get("id", "") for m in parsed["data"][:10] if m.get("id")]
                    elif isinstance(parsed.get("models"), list):
                        models = [m.get("name", "") for m in parsed["models"][:10] if m.get("name")]
                except Exception:
                    pass
                results.append(
                    {
                        "id": spec["id"],
                        "name": spec["name"],
                        "env_var": spec["env_var"],
                        "status": ProviderHealthStatus.HEALTHY.value,
                        "models": models,
                        "detail": f"Connected (HTTP {code}).",
                    }
                )
            elif code in (401, 403):
                results.append(
                    {
                        "id": spec["id"],
                        "name": spec["name"],
                        "env_var": spec["env_var"],
                        "status": ProviderHealthStatus.AUTH_FAILED.value,
                        "models": [],
                        "detail": f"Authentication failed (HTTP {code}).",
                    }
                )
            elif code >= 500:
                results.append(
                    {
                        "id": spec["id"],
                        "name": spec["name"],
                        "env_var": spec["env_var"],
                        "status": ProviderHealthStatus.DEGRADED.value,
                        "models": [],
                        "detail": f"Provider returned HTTP {code}.",
                    }
                )
            else:
                results.append(
                    {
                        "id": spec["id"],
                        "name": spec["name"],
                        "env_var": spec["env_var"],
                        "status": ProviderHealthStatus.UNAVAILABLE.value,
                        "models": [],
                        "detail": resp.get("error", "Connection failed."),
                    }
                )
        return results

    def check_mcp_servers(self) -> Dict[str, Any]:
        mcp_path = self.workspace_root / ".mcp.json"
        if not mcp_path.exists():
            return {"status": "NOT_CONFIGURED", "servers": [], "errors": [".mcp.json not found"]}
        try:
            data = json.loads(mcp_path.read_text(encoding="utf-8"))
        except Exception as exc:
            return {"status": "UNAVAILABLE", "servers": [], "errors": [f"Invalid .mcp.json: {exc}"]}

        servers_cfg = data.get("mcpServers") or {}
        servers: List[Dict[str, Any]] = []
        errors: List[str] = []
        for name, cfg in servers_cfg.items():
            cmd = cfg.get("command")
            args = cfg.get("args") or []
            entry_ok = bool(cmd)
            detail = "Configured"
            if args and str(args[0]).endswith(".py"):
                script_path = self.workspace_root / str(args[0])
                if not script_path.exists():
                    entry_ok = False
                    detail = f"Missing server script: {args[0]}"
                    errors.append(f"{name}: {detail}")
            elif len(args) >= 2 and args[0] == "-m":
                mod_rel = str(args[1]).replace(".", "/") + ".py"
                if not (self.workspace_root / mod_rel).exists():
                    entry_ok = False
                    detail = f"Missing module: {args[1]}"
                    errors.append(f"{name}: {detail}")
            servers.append(
                {
                    "name": name,
                    "command": cmd,
                    "args": args,
                    "status": "HEALTHY" if entry_ok else "UNAVAILABLE",
                    "detail": detail,
                }
            )
        overall = "HEALTHY" if servers and not errors else ("DEGRADED" if servers else "NOT_CONFIGURED")
        return {"status": overall, "servers": servers, "errors": errors}

    def check_plugins(self) -> Dict[str, Any]:
        candidates = [
            "plugin.json",
            ".claude-plugin/plugin.json",
            ".codex-plugin/plugin.json",
            ".agent-plugin/plugin.json",
            "plugins/openclone-antigravity/plugin.json",
        ]
        plugins: List[Dict[str, Any]] = []
        errors: List[str] = []
        for rel in candidates:
            fp = self.workspace_root / rel
            if not fp.exists():
                continue
            try:
                data = json.loads(fp.read_text(encoding="utf-8"))
            except Exception as exc:
                errors.append(f"{rel}: invalid JSON ({exc})")
                plugins.append({"manifest": rel, "status": "UNAVAILABLE", "errors": [str(exc)]})
                continue

            p_errors: List[str] = []
            if not data.get("name"):
                p_errors.append("missing 'name'")
            if not data.get("version"):
                p_errors.append("missing 'version'")
            for skill_rel in data.get("skills", []):
                if not (self.workspace_root / str(skill_rel)).exists():
                    p_errors.append(f"missing skill path: {skill_rel}")
            for agent_rel in data.get("agents", []):
                if not (self.workspace_root / str(agent_rel)).exists():
                    p_errors.append(f"missing agent path: {agent_rel}")

            status = "HEALTHY" if not p_errors else "DEGRADED"
            if p_errors:
                errors.extend(f"{rel}: {e}" for e in p_errors)
            plugins.append(
                {
                    "manifest": rel,
                    "name": data.get("name", ""),
                    "version": data.get("version", ""),
                    "status": status,
                    "errors": p_errors,
                }
            )
        overall = "HEALTHY" if plugins and not errors else ("DEGRADED" if plugins else "NOT_CONFIGURED")
        return {"status": overall, "plugins": plugins, "errors": errors}
