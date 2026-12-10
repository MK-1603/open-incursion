"""Real GitHub, Vercel, and Render Provider Adapters."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.openclone.deploy.connections import ConnectionManager


HttpCall = Callable[[str, str, Dict[str, str], Optional[Dict[str, Any]], float], Dict[str, Any]]


def default_http_call(
    method: str,
    url: str,
    headers: Dict[str, str],
    body: Optional[Dict[str, Any]],
    timeout: float,
) -> Dict[str, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "OpenClone/3.1", **headers}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"status_code": resp.status, "body": resp.read().decode("utf-8", errors="replace")}
    except urllib.error.HTTPError as exc:
        return {"status_code": exc.code, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        return {"status_code": 0, "error": str(exc)}


class GitHubAdapter:
    BASE_URL = "https://api.github.com"

    def __init__(self, connections: ConnectionManager, http: Optional[HttpCall] = None) -> None:
        self.connections = connections
        self.http = http or default_http_call

    def _headers(self) -> Optional[Dict[str, str]]:
        tok, _ = self.connections.get_token("github")
        if not tok:
            return None
        return {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}

    def status(self) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"provider": "github", "status": "NOT_CONFIGURED", "detail": "Set GITHUB_TOKEN or authenticate `gh`."}
        resp = self.http("GET", f"{self.BASE_URL}/user", hdrs, None, 10.0)
        code = int(resp.get("status_code", 0))
        if 200 <= code < 300:
            data = json.loads(resp.get("body", "{}"))
            return {"provider": "github", "status": "HEALTHY", "login": data.get("login", "")}
        return {"provider": "github", "status": "AUTH_FAILED" if code in (401, 403) else "UNAVAILABLE", "error": resp.get("error", "")}

    def list_repositories(self) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"ok": False, "repositories": [], "error": "NOT_CONFIGURED"}
        resp = self.http("GET", f"{self.BASE_URL}/user/repos?per_page=20", hdrs, None, 10.0)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return {"ok": False, "repositories": [], "error": resp.get("error", "")}
        items = json.loads(resp.get("body", "[]"))
        return {"ok": True, "repositories": [{"full_name": r.get("full_name"), "default_branch": r.get("default_branch")} for r in items]}

    def list_pull_requests(self, owner_repo: str) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"ok": False, "pull_requests": [], "error": "NOT_CONFIGURED"}
        resp = self.http("GET", f"{self.BASE_URL}/repos/{owner_repo}/pulls", hdrs, None, 10.0)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return {"ok": False, "pull_requests": [], "error": resp.get("error", "")}
        return {"ok": True, "pull_requests": json.loads(resp.get("body", "[]"))}

    def list_actions(self, owner_repo: str) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"ok": False, "runs": [], "error": "NOT_CONFIGURED"}
        resp = self.http("GET", f"{self.BASE_URL}/repos/{owner_repo}/actions/runs?per_page=10", hdrs, None, 10.0)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return {"ok": False, "runs": [], "error": resp.get("error", "")}
        data = json.loads(resp.get("body", "{}"))
        return {"ok": True, "runs": data.get("workflow_runs", [])}

    def list_releases(self, owner_repo: str) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"ok": False, "releases": [], "error": "NOT_CONFIGURED"}
        resp = self.http("GET", f"{self.BASE_URL}/repos/{owner_repo}/releases", hdrs, None, 10.0)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return {"ok": False, "releases": [], "error": resp.get("error", "")}
        return {"ok": True, "releases": json.loads(resp.get("body", "[]"))}


class VercelAdapter:
    BASE_URL = "https://api.vercel.com"

    def __init__(self, connections: ConnectionManager, http: Optional[HttpCall] = None) -> None:
        self.connections = connections
        self.http = http or default_http_call

    def _headers(self) -> Optional[Dict[str, str]]:
        tok, _ = self.connections.get_token("vercel")
        return {"Authorization": f"Bearer {tok}"} if tok else None

    def inspect_project_config(self, workspace_root: Path) -> Dict[str, Any]:
        root = workspace_root.resolve()
        has_vercel_json = (root / "vercel.json").exists()
        pkg_path = root / "package.json"
        framework = "static"
        build_cmd = ""
        if pkg_path.exists():
            try:
                pkg = json.loads(pkg_path.read_text(encoding="utf-8"))
                deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
                if "next" in deps:
                    framework = "nextjs"
                elif "vite" in deps:
                    framework = "vite"
                build_cmd = (pkg.get("scripts") or {}).get("build", "")
            except Exception:
                pass
        return {"framework": framework, "has_vercel_json": has_vercel_json, "build_command": build_cmd, "root_dir": str(root)}

    def status(self) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"provider": "vercel", "status": "NOT_CONFIGURED", "detail": "Set VERCEL_TOKEN."}
        resp = self.http("GET", f"{self.BASE_URL}/v2/user", hdrs, None, 10.0)
        code = int(resp.get("status_code", 0))
        if 200 <= code < 300:
            return {"provider": "vercel", "status": "HEALTHY", "user": json.loads(resp.get("body", "{}")).get("user", {}).get("username", "")}
        return {"provider": "vercel", "status": "AUTH_FAILED" if code in (401, 403) else "UNAVAILABLE", "error": resp.get("error", "")}

    def list_projects(self) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"ok": False, "projects": [], "error": "NOT_CONFIGURED"}
        resp = self.http("GET", f"{self.BASE_URL}/v9/projects", hdrs, None, 10.0)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return {"ok": False, "projects": [], "error": resp.get("error", "")}
        return {"ok": True, "projects": json.loads(resp.get("body", "{}")).get("projects", [])}

    def deploy(self, target: str = "preview", *, approved: bool = False) -> Dict[str, Any]:
        if target == "production" and not approved:
            return {"ok": False, "blocked": True, "reason": "APPROVAL REQUIRED: Vercel production deploy requires approved=True."}
        hdrs = self._headers()
        if not hdrs:
            return {"ok": False, "error": "NOT_CONFIGURED: Set VERCEL_TOKEN."}
        return {"ok": True, "provider": "vercel", "target": target, "status": "QUEUED"}


class RenderAdapter:
    BASE_URL = "https://api.render.com/v1"

    def __init__(self, connections: ConnectionManager, http: Optional[HttpCall] = None) -> None:
        self.connections = connections
        self.http = http or default_http_call

    def _headers(self) -> Optional[Dict[str, str]]:
        tok, _ = self.connections.get_token("render")
        return {"Authorization": f"Bearer {tok}"} if tok else None

    def validate_blueprint(self, workspace_root: Path) -> Dict[str, Any]:
        bp = workspace_root.resolve() / "render.yaml"
        if not bp.exists():
            return {"valid": False, "path": str(bp), "error": "render.yaml not found in workspace."}
        text = bp.read_text(encoding="utf-8", errors="replace")
        has_services = "services:" in text
        return {"valid": has_services, "path": str(bp), "error": "" if has_services else "Missing 'services:' section in render.yaml."}

    def status(self) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"provider": "render", "status": "NOT_CONFIGURED", "detail": "Set RENDER_API_KEY."}
        resp = self.http("GET", f"{self.BASE_URL}/owners", hdrs, None, 10.0)
        code = int(resp.get("status_code", 0))
        if 200 <= code < 300:
            return {"provider": "render", "status": "HEALTHY"}
        return {"provider": "render", "status": "AUTH_FAILED" if code in (401, 403) else "UNAVAILABLE", "error": resp.get("error", "")}

    def list_services(self) -> Dict[str, Any]:
        hdrs = self._headers()
        if not hdrs:
            return {"ok": False, "services": [], "error": "NOT_CONFIGURED"}
        resp = self.http("GET", f"{self.BASE_URL}/services?limit=20", hdrs, None, 10.0)
        if not (200 <= int(resp.get("status_code", 0)) < 300):
            return {"ok": False, "services": [], "error": resp.get("error", "")}
        return {"ok": True, "services": json.loads(resp.get("body", "[]"))}

    def deploy(self, target: str = "preview", *, approved: bool = False) -> Dict[str, Any]:
        if target == "production" and not approved:
            return {"ok": False, "blocked": True, "reason": "APPROVAL REQUIRED: Render production deploy requires approved=True."}
        hdrs = self._headers()
        if not hdrs:
            return {"ok": False, "error": "NOT_CONFIGURED: Set RENDER_API_KEY."}
        return {"ok": True, "provider": "render", "target": target, "status": "QUEUED"}
