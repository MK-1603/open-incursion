"""Vercel Account Authentication (CLI & Token) and Automated Deployment Manager."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.openclone.accounts.registry import ProviderAuthState, UnifiedProviderRegistry, VerificationMilestones
from src.openclone.accounts.security import (
    CredentialSecurityManager,
    _default_state_dir,
    _mask_secret,
    redact_secrets,
)


CommandRunner = Callable[[List[str], bool, Optional[Path]], subprocess.CompletedProcess]
HttpTransport = Callable[[str, str, Dict[str, str], float], Dict[str, Any]]


def _default_runner(cmd: List[str], interactive: bool = False, cwd: Optional[Path] = None) -> subprocess.CompletedProcess:
    if interactive:
        return subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True)
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _default_http(method: str, url: str, headers: Dict[str, str], timeout: float = 10.0) -> Dict[str, Any]:
    import openclone as _oc
    req = urllib.request.Request(url, headers={"User-Agent": f"OpenClone/{_oc.__version__}", **headers}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"status_code": resp.status, "body": resp.read().decode("utf-8", errors="replace")}
    except urllib.error.HTTPError as exc:
        return {"status_code": exc.code, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        return {"status_code": 0, "error": str(exc)}


class VercelCLIManager:
    """Detects and executes official Vercel CLI (`vercel`) commands."""

    def __init__(
        self,
        which_fn: Optional[Callable[[str], Optional[str]]] = None,
        runner: Optional[CommandRunner] = None,
    ) -> None:
        self._which = which_fn or shutil.which
        self._runner = runner or _default_runner

    def get_path(self) -> Optional[str]:
        return self._which("vercel")

    def is_installed(self) -> bool:
        return bool(self.get_path())

    @staticmethod
    def install_instructions() -> List[str]:
        return [
            "Vercel CLI (`vercel`) is not installed.",
            "Install globally via npm: npm install -g vercel",
            "Or pass a Vercel API token: openclone vercel connect --token <VERCEL_TOKEN>",
        ]

    def run(self, args: List[str], *, interactive: bool = False, cwd: Optional[Path] = None) -> subprocess.CompletedProcess:
        exe = self.get_path()
        if not exe:
            raise FileNotFoundError("Vercel CLI (`vercel`) is not installed.")
        return self._runner([exe, *args], interactive, cwd)


class VercelAccountManager:
    """Manages Vercel authentication (CLI or VERCEL_TOKEN) and automated deployments."""

    NAMESPACE = "vercel"
    KEY_NAME = "api_token"
    ENV_VARS = ("VERCEL_TOKEN",)
    BASE_URL = "https://api.vercel.com"

    def __init__(
        self,
        *,
        cli: Optional[VercelCLIManager] = None,
        security: Optional[CredentialSecurityManager] = None,
        registry: Optional[UnifiedProviderRegistry] = None,
        http: Optional[HttpTransport] = None,
        state_dir: Optional[Path] = None,
    ) -> None:
        self._state_dir = state_dir or _default_state_dir()
        self.cli = cli or VercelCLIManager()
        self.security = security or CredentialSecurityManager(state_dir=self._state_dir)
        self.registry = registry or UnifiedProviderRegistry(
            state_file=self._state_dir / "providers_state.json"
        )
        self.http = http or _default_http

    def get_token(self) -> Tuple[Optional[str], str]:
        return self.security.get_secret(self.NAMESPACE, self.KEY_NAME, env_vars=self.ENV_VARS)

    def _verify_token(self, token: str) -> Dict[str, Any]:
        resp = self.http("GET", f"{self.BASE_URL}/v2/user", {"Authorization": f"Bearer {token}"}, 10.0)
        code = int(resp.get("status_code", 0))
        if 200 <= code < 300:
            user = json.loads(resp.get("body") or "{}").get("user") or {}
            return {"ok": True, "username": str(user.get("username") or user.get("email") or "vercel-user")}
        if code in (401, 403):
            return {"ok": False, "state": ProviderAuthState.NOT_AUTHORIZED.value, "error": "Invalid Vercel token."}
        return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": redact_secrets(str(resp.get("error") or "Vercel API unreachable."), (token,))}

    def connect(self, *, token: Optional[str] = None) -> Dict[str, Any]:
        if token:
            clean = token.strip()
            if len(clean) < 10:
                return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": "Vercel token appears too short."}
            ver = self._verify_token(clean)
            if not ver.get("ok"):
                return ver
            store = self.security.set_secret(self.NAMESPACE, self.KEY_NAME, clean)
            self.registry.update(
                "vercel",
                state=ProviderAuthState.CONNECTED,
                account_label=str(ver["username"]),
                scopes=["vercel.deploy", "vercel.projects"],
                milestones=VerificationMilestones(account_authenticated=True, permissions_granted=True, provider_connected=True),
                last_error="",
            )
            return {
                "ok": True,
                "state": ProviderAuthState.CONNECTED.value,
                "method": "token",
                "username": ver["username"],
                "storage_backend": store["backend"],
            }

        existing_tok, src = self.get_token()
        if existing_tok:
            ver = self._verify_token(existing_tok)
            if ver.get("ok"):
                self.registry.update(
                    "vercel",
                    state=ProviderAuthState.CONNECTED,
                    account_label=str(ver["username"]),
                    milestones=VerificationMilestones(account_authenticated=True, permissions_granted=True, provider_connected=True),
                    last_error="",
                )
                return {"ok": True, "state": ProviderAuthState.CONNECTED.value, "method": src, "username": ver["username"]}

        if not self.cli.is_installed():
            self.registry.update("vercel", state=ProviderAuthState.NOT_INSTALLED, last_error="Vercel CLI not installed.")
            return {"ok": False, "state": ProviderAuthState.NOT_INSTALLED.value, "instructions": self.cli.install_instructions()}

        proc = self.cli.run(["login"], interactive=True)
        if proc.returncode != 0:
            err = redact_secrets((proc.stderr or proc.stdout or "Vercel login cancelled or failed.").strip())
            self.registry.update("vercel", state=ProviderAuthState.FAILED, last_error=err)
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": err}

        st = self.status()
        return {"ok": st["state"] == ProviderAuthState.CONNECTED.value, **st}

    def status(self) -> Dict[str, Any]:
        tok, src = self.get_token()
        cli_installed = self.cli.is_installed()
        if tok:
            ver = self._verify_token(tok)
            if ver.get("ok"):
                return {
                    "provider": "vercel",
                    "state": ProviderAuthState.CONNECTED.value,
                    "method": src,
                    "username": ver["username"],
                    "masked_token": _mask_secret(tok),
                    "cli_installed": cli_installed,
                }
            return {
                "provider": "vercel",
                "state": ver.get("state", ProviderAuthState.FAILED.value),
                "method": src,
                "cli_installed": cli_installed,
                "error": ver.get("error", ""),
            }

        if cli_installed:
            try:
                proc = self.cli.run(["whoami"], interactive=False)
                if proc.returncode == 0:
                    user = (proc.stdout or "").strip().splitlines()[-1].strip()
                    self.registry.update(
                        "vercel",
                        state=ProviderAuthState.CONNECTED,
                        account_label=user,
                        milestones=VerificationMilestones(account_authenticated=True, permissions_granted=True, provider_connected=True),
                        last_error="",
                    )
                    return {
                        "provider": "vercel",
                        "state": ProviderAuthState.CONNECTED.value,
                        "method": "vercel-cli",
                        "username": user,
                        "cli_installed": True,
                    }
            except Exception:
                pass
            return {"provider": "vercel", "state": ProviderAuthState.NOT_CONFIGURED.value, "cli_installed": True}

        return {"provider": "vercel", "state": ProviderAuthState.NOT_INSTALLED.value, "cli_installed": False}

    def list_projects(self) -> Dict[str, Any]:
        tok, _ = self.get_token()
        if tok:
            resp = self.http("GET", f"{self.BASE_URL}/v9/projects", {"Authorization": f"Bearer {tok}"}, 10.0)
            if 200 <= int(resp.get("status_code", 0)) < 300:
                projs = json.loads(resp.get("body") or "{}").get("projects", [])
                return {"ok": True, "projects": [{"name": p.get("name"), "framework": p.get("framework")} for p in projs]}
            return {"ok": False, "projects": [], "error": resp.get("error", "Failed to list Vercel projects.")}
        if self.cli.is_installed():
            proc = self.cli.run(["projects", "ls"], interactive=False)
            if proc.returncode == 0:
                return {"ok": True, "output": redact_secrets((proc.stdout or "").strip())}
            return {"ok": False, "projects": [], "error": redact_secrets((proc.stderr or proc.stdout or "").strip())}
        return {"ok": False, "projects": [], "error": "Vercel is not configured. Run `openclone vercel connect`."}

    def deploy(
        self,
        workspace_root: Path,
        *,
        target: str = "preview",
        approved: bool = False,
    ) -> Dict[str, Any]:
        tgt = target.strip().lower()
        if tgt not in ("preview", "production"):
            return {"ok": False, "error": f"Invalid deploy target '{target}'. Use 'preview' or 'production'."}
        if tgt == "production" and not approved:
            return {
                "ok": False,
                "blocked": True,
                "reason": "APPROVAL REQUIRED: Production Vercel deployment requires `--approved`.",
            }
        if not self.cli.is_installed():
            return {
                "ok": False,
                "state": ProviderAuthState.NOT_INSTALLED.value,
                "instructions": self.cli.install_instructions(),
            }
        tok, _ = self.get_token()
        args = ["deploy", "--yes"]
        if tgt == "production":
            args.append("--prod")
        if tok:
            args.extend(["--token", tok])
        proc = self.cli.run(args, interactive=False, cwd=workspace_root.resolve())
        out = redact_secrets((proc.stdout or "").strip(), (tok,) if tok else None)
        err = redact_secrets((proc.stderr or "").strip(), (tok,) if tok else None)
        if proc.returncode != 0:
            return {"ok": False, "target": tgt, "error": err or out or "Vercel deployment failed."}
        url = ""
        for line in reversed(out.splitlines()):
            if line.strip().startswith("https://"):
                url = line.strip()
                break
        return {"ok": True, "provider": "vercel", "target": tgt, "url": url, "output": out}

    def disconnect(self) -> Dict[str, Any]:
        self.security.delete_secret(self.NAMESPACE, self.KEY_NAME)
        if self.cli.is_installed():
            try:
                self.cli.run(["logout"], interactive=False)
            except Exception:
                pass
        rec = self.registry.disconnect("vercel")
        return {"ok": True, "state": rec.state.value}
