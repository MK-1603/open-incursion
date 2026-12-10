"""Claude Code CLI & Anthropic API Provider Integration."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from src.openclone.accounts.registry import (
    ProviderAuthState,
    UnifiedProviderRegistry,
    VerificationMilestones,
)
from src.openclone.accounts.security import (
    CredentialSecurityManager,
    _default_state_dir,
    _mask_secret,
    redact_secrets,
)
from src.openclone.ai.adapters import AnthropicAdapter, HttpTransport


CommandRunner = Callable[[List[str], bool], subprocess.CompletedProcess]


def _default_runner(cmd: List[str], interactive: bool = False) -> subprocess.CompletedProcess:
    if interactive:
        return subprocess.run(cmd, text=True)
    return subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=20,
    )


class ClaudeCLIManager:
    """Detects and interacts with the official Claude Code CLI (`claude`)."""

    def __init__(
        self,
        which_fn: Optional[Callable[[str], Optional[str]]] = None,
        runner: Optional[CommandRunner] = None,
        platform_name: Optional[str] = None,
    ) -> None:
        self._which = which_fn or shutil.which
        self._runner = runner or _default_runner
        self._platform = platform_name or sys.platform

    def get_path(self) -> Optional[str]:
        return self._which("claude")

    def is_installed(self) -> bool:
        return bool(self.get_path())

    def get_version(self) -> Optional[str]:
        exe = self.get_path()
        if not exe:
            return None
        try:
            proc = self._runner([exe, "--version"], False)
            if proc.returncode == 0:
                lines = (proc.stdout or "").strip().splitlines()
                return lines[0] if lines else "claude"
        except Exception:
            pass
        return None

    def install_instructions(self) -> List[str]:
        if self._platform == "win32":
            return [
                "Claude Code CLI (`claude`) is not installed.",
                "Install on Windows (PowerShell): irm https://claude.ai/install.ps1 | iex",
                "Or via WinGet: winget install Anthropic.ClaudeCode",
                "Alternatively, configure API authentication: claude connect --api-key <ANTHROPIC_API_KEY>",
            ]
        return [
            "Claude Code CLI (`claude`) is not installed.",
            "Install on macOS/Linux: curl -fsSL https://claude.ai/install.sh | bash",
            "Alternatively, configure API authentication: claude connect --api-key <ANTHROPIC_API_KEY>",
        ]

    def auth_status(self) -> Dict[str, Any]:
        exe = self.get_path()
        if not exe:
            return {"installed": False, "authenticated": False, "state": ProviderAuthState.NOT_INSTALLED.value}
        try:
            proc = self._runner([exe, "auth", "status"], False)
        except Exception as exc:
            return {
                "installed": True,
                "authenticated": False,
                "state": ProviderAuthState.FAILED.value,
                "error": redact_secrets(str(exc)),
            }

        raw = redact_secrets((proc.stdout or proc.stderr or "").strip())
        if proc.returncode != 0:
            low = raw.lower()
            st = ProviderAuthState.EXPIRED if "expired" in low else ProviderAuthState.NOT_CONFIGURED
            return {"installed": True, "authenticated": False, "state": st.value, "detail": raw}

        parsed: Dict[str, Any] = {}
        try:
            parsed = json.loads(proc.stdout or "{}")
        except Exception:
            parsed = {}
        account = str(parsed.get("email") or parsed.get("account") or parsed.get("authMethod") or "claude-cli")
        return {
            "installed": True,
            "authenticated": True,
            "state": ProviderAuthState.CONNECTED.value,
            "account": account,
            "auth_method": parsed.get("authMethod", "cli"),
        }

    def login(self, *, sso: bool = False, console: bool = False, email: Optional[str] = None) -> Dict[str, Any]:
        exe = self.get_path()
        if not exe:
            return {
                "ok": False,
                "state": ProviderAuthState.NOT_INSTALLED.value,
                "instructions": self.install_instructions(),
            }
        cmd = [exe, "auth", "login"]
        if sso:
            cmd.append("--sso")
        if console:
            cmd.append("--console")
        if email:
            cmd.extend(["--email", email.strip()])
        proc = self._runner(cmd, True)
        if proc.returncode != 0:
            err = redact_secrets((proc.stderr or proc.stdout or "Claude CLI authentication failed or cancelled.").strip())
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": err}
        st = self.auth_status()
        return {"ok": bool(st.get("authenticated")), **st}

    def logout(self) -> Dict[str, Any]:
        exe = self.get_path()
        if not exe:
            return {"ok": True}
        try:
            self._runner([exe, "auth", "logout"], False)
        except Exception:
            pass
        return {"ok": True}


class ClaudeProvider:
    """Unified Claude Provider supporting Claude Code CLI and Anthropic API."""

    NAMESPACE = "claude-api"
    KEY_NAME = "api_key"
    ENV_VARS = ("ANTHROPIC_API_KEY",)
    DEFAULT_MODEL = "claude-3-5-sonnet-latest"

    def __init__(
        self,
        *,
        cli: Optional[ClaudeCLIManager] = None,
        security: Optional[CredentialSecurityManager] = None,
        registry: Optional[UnifiedProviderRegistry] = None,
        transport: Optional[HttpTransport] = None,
        state_dir: Optional[Path] = None,
        stream_transport: Optional[Callable[[str, Dict[str, str], Dict[str, Any], float], Iterator[str]]] = None,
    ) -> None:
        self._state_dir = state_dir or _default_state_dir()
        self.cli = cli or ClaudeCLIManager()
        self.security = security or CredentialSecurityManager(state_dir=self._state_dir)
        self.registry = registry or UnifiedProviderRegistry(
            state_file=self._state_dir / "providers_state.json"
        )
        self.adapter = AnthropicAdapter(transport=transport)
        self._stream_transport = stream_transport or self._default_stream_transport
        self._config_file = self._state_dir / "claude_config.json"
        self._accounts_file = self._state_dir / "claude_accounts.json"
        self._accounts_meta: Dict[str, Any] = {"active_account": "", "accounts": {}}
        self._load_accounts_meta()
        self.selected_model = self._load_selected_model()

    def _load_accounts_meta(self) -> None:
        if not self._accounts_file.exists():
            return
        try:
            data = json.loads(self._accounts_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._accounts_meta["active_account"] = str(data.get("active_account", ""))
                self._accounts_meta["accounts"] = dict(data.get("accounts") or {})
        except Exception:
            pass

    def _save_accounts_meta(self) -> None:
        try:
            self._accounts_file.parent.mkdir(parents=True, exist_ok=True)
            self._accounts_file.write_text(json.dumps(self._accounts_meta, indent=2), encoding="utf-8")
        except OSError:
            pass

    def get_active_account_id(self) -> str:
        return str(self._accounts_meta.get("active_account", "")).strip()

    def _cred_key_for(self, account_id: Optional[str] = None) -> str:
        aid = (account_id or self.get_active_account_id()).strip()
        return f"{self.KEY_NAME}:{aid}" if aid else self.KEY_NAME

    def list_accounts(self) -> List[Dict[str, Any]]:
        active = self.get_active_account_id()
        return [{**dict(m), "active": (aid == active)} for aid, m in (self._accounts_meta.get("accounts") or {}).items()]

    def switch_account(self, account_id: str) -> Dict[str, Any]:
        aid = account_id.strip()
        accounts = self._accounts_meta.get("accounts") or {}
        if aid not in accounts:
            return {"ok": False, "error": f"Claude account '{account_id}' not found."}
        key, _ = self.security.get_secret(self.NAMESPACE, self._cred_key_for(aid))
        if not key:
            return {"ok": False, "error": f"Credentials for '{aid}' are missing; reconnect with `claude connect --account {aid} --api-key ...`."}
        self._accounts_meta["active_account"] = aid
        self._save_accounts_meta()
        self.registry.update("claude", state=ProviderAuthState.CONNECTED, account_label=aid, last_error="")
        return {"ok": True, "active_account": aid}

    def _load_selected_model(self) -> str:
        if self._config_file.exists():
            try:
                data = json.loads(self._config_file.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("selected_model"):
                    return str(data["selected_model"])
            except Exception:
                pass
        return self.DEFAULT_MODEL

    def configure(self, *, model: Optional[str] = None) -> Dict[str, Any]:
        if model:
            self.selected_model = model.strip()
            try:
                self._config_file.parent.mkdir(parents=True, exist_ok=True)
                self._config_file.write_text(
                    json.dumps({"selected_model": self.selected_model}, indent=2),
                    encoding="utf-8",
                )
            except OSError:
                pass
        return {"ok": True, "selected_model": self.selected_model}

    def get_api_key(self) -> Tuple[Optional[str], str]:
        aid = self.get_active_account_id()
        if aid:
            val, src = self.security.get_secret(self.NAMESPACE, self._cred_key_for(aid))
            if val:
                return val, src
        return self.security.get_secret(self.NAMESPACE, self.KEY_NAME, env_vars=self.ENV_VARS)

    def _validate_api_key(self, api_key: str) -> Dict[str, Any]:
        res = self.adapter.test_connection(api_key, timeout=10.0)
        code = int(res.get("status_code", 0))
        if 200 <= code < 300:
            return {"ok": True, "state": ProviderAuthState.CONNECTED.value, "status_code": code}
        if code in (401, 403):
            return {
                "ok": False,
                "state": ProviderAuthState.NOT_AUTHORIZED.value,
                "error": redact_secrets(str(res.get("error") or "Invalid Anthropic API key."), (api_key,)),
            }
        if code == 429:
            return {"ok": False, "state": ProviderAuthState.CONNECTED.value, "rate_limited": True, "error": "Anthropic API rate limit reached (HTTP 429)."}
        return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": redact_secrets(str(res.get("error") or "Anthropic API connection failed."), (api_key,))}

    def connect(
        self,
        *,
        mode: str = "auto",
        api_key: Optional[str] = None,
        account_id: Optional[str] = None,
        sso: bool = False,
        console: bool = False,
        email: Optional[str] = None,
    ) -> Dict[str, Any]:
        # 1. Explicit API key mode
        if api_key:
            clean = api_key.strip()
            if len(clean) < 10:
                return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": "Anthropic API key appears too short."}
            val = self._validate_api_key(clean)
            if not val.get("ok"):
                self.registry.update("claude", state=ProviderAuthState(val["state"]), last_error=str(val.get("error", "")))
                return val
            aid = (account_id or f"api-{_mask_secret(clean)}").strip()
            store = self.security.set_secret(self.NAMESPACE, self._cred_key_for(aid), clean)
            self._accounts_meta["active_account"] = aid
            self._accounts_meta.setdefault("accounts", {})[aid] = {"account_id": aid, "method": "api", "masked": _mask_secret(clean)}
            self._save_accounts_meta()
            self.registry.update(
                "claude",
                state=ProviderAuthState.CONNECTED,
                account_label=aid,
                scopes=["anthropic.messages", "anthropic.models"],
                milestones=VerificationMilestones(
                    account_authenticated=True,
                    permissions_granted=True,
                    provider_connected=True,
                ),
                last_error="",
            )
            return {
                "ok": True,
                "state": ProviderAuthState.CONNECTED.value,
                "method": "api",
                "account_id": aid,
                "storage_backend": store["backend"],
            }

        # 2. Reuse existing API env/keyring auth if mode == api or auto
        existing_key, src = self.get_api_key()
        if mode == "api" or (mode == "auto" and existing_key and not self.cli.is_installed()):
            if not existing_key:
                return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "error": "Set ANTHROPIC_API_KEY or pass --api-key."}
            val = self._validate_api_key(existing_key)
            if val.get("ok"):
                self.registry.update(
                    "claude",
                    state=ProviderAuthState.CONNECTED,
                    account_label=f"api:{_mask_secret(existing_key)}",
                    scopes=["anthropic.messages", "anthropic.models"],
                    milestones=VerificationMilestones(account_authenticated=True, permissions_granted=True, provider_connected=True),
                    last_error="",
                )
            return {"method": "api", "source": src, **val}

        # 3. Claude Code CLI authentication
        if not self.cli.is_installed():
            self.registry.update("claude", state=ProviderAuthState.NOT_INSTALLED, last_error="Claude CLI not installed.")
            return {
                "ok": False,
                "state": ProviderAuthState.NOT_INSTALLED.value,
                "instructions": self.cli.install_instructions(),
            }

        # Reuse existing CLI authentication if already authenticated
        cli_st = self.cli.auth_status()
        if cli_st.get("authenticated"):
            self.registry.update(
                "claude",
                state=ProviderAuthState.CONNECTED,
                account_label=str(cli_st.get("account", "claude-cli")),
                scopes=["claude.cli"],
                milestones=VerificationMilestones(account_authenticated=True, permissions_granted=True, provider_connected=True),
                last_error="",
            )
            return {"ok": True, "method": "cli", "reused_existing": True, **cli_st}

        login_res = self.cli.login(sso=sso, console=console, email=email)
        st_val = ProviderAuthState(login_res.get("state", ProviderAuthState.FAILED.value))
        self.registry.update(
            "claude",
            state=st_val,
            account_label=str(login_res.get("account", "")),
            scopes=["claude.cli"] if login_res.get("ok") else [],
            milestones=VerificationMilestones(
                browser_opened=bool(login_res.get("ok")),
                account_authenticated=bool(login_res.get("ok")),
                permissions_granted=bool(login_res.get("ok")),
                provider_connected=bool(login_res.get("ok")),
            ),
            last_error=str(login_res.get("error", "")),
        )
        return {"method": "cli", **login_res}

    def status(self) -> Dict[str, Any]:
        cli_installed = self.cli.is_installed()
        cli_st = self.cli.auth_status() if cli_installed else {"installed": False, "authenticated": False}
        api_key, api_src = self.get_api_key()
        api_configured = bool(api_key)

        if cli_st.get("authenticated"):
            state = ProviderAuthState.CONNECTED.value
            method = "cli"
            account = str(cli_st.get("account", "claude-cli"))
        elif api_configured:
            val = self._validate_api_key(api_key or "")
            state = val["state"]
            method = "api"
            account = f"api:{_mask_secret(api_key)}"
        elif cli_installed:
            state = ProviderAuthState.NOT_CONFIGURED.value
            method = "cli"
            account = ""
        else:
            state = ProviderAuthState.NOT_INSTALLED.value
            method = "none"
            account = ""

        return {
            "provider": "claude",
            "state": state,
            "method": method,
            "account": account,
            "cli_installed": cli_installed,
            "cli_version": self.cli.get_version() if cli_installed else None,
            "cli_authenticated": bool(cli_st.get("authenticated")),
            "api_configured": api_configured,
            "api_source": api_src,
            "selected_model": self.selected_model,
        }

    def list_models(self) -> Dict[str, Any]:
        api_key, _ = self.get_api_key()
        if api_key:
            models = self.adapter.list_models(api_key, timeout=10.0)
            if models:
                return {"ok": True, "source": "anthropic-api", "models": models}
            val = self._validate_api_key(api_key)
            return {"ok": False, "state": val["state"], "models": [], "error": val.get("error", "Failed to list Claude models.")}

        cli_st = self.cli.auth_status()
        if cli_st.get("authenticated"):
            return {
                "ok": True,
                "source": "claude-cli",
                "models": [self.selected_model],
                "note": "Authenticated via Claude Code CLI. Configure ANTHROPIC_API_KEY for full API model discovery.",
            }
        return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "models": [], "error": "Claude is not connected."}

    def test(self, prompt: str = "Reply with OK.", model: Optional[str] = None) -> Dict[str, Any]:
        mdl = model or self.selected_model
        api_key, _ = self.get_api_key()
        if api_key:
            resp = self.adapter.generate(api_key, prompt, model=mdl, timeout=20.0)
            if resp.ok:
                self.registry.update(
                    "claude",
                    state=ProviderAuthState.CONNECTED,
                    milestones=VerificationMilestones(
                        account_authenticated=True,
                        permissions_granted=True,
                        provider_connected=True,
                        model_inference_verified=True,
                    ),
                    last_error="",
                )
                return {"ok": True, "method": "api", "model": mdl, "text": resp.text}
            return {"ok": False, "method": "api", "state": resp.status, "error": redact_secrets(resp.error, (api_key,))}

        cli_st = self.cli.auth_status()
        if cli_st.get("authenticated") and self.cli.is_installed():
            exe = self.cli.get_path() or "claude"
            proc = self.cli._runner([exe, "-p", prompt], False)
            if proc.returncode == 0:
                return {"ok": True, "method": "cli", "model": mdl, "text": redact_secrets((proc.stdout or "").strip())}
            return {"ok": False, "method": "cli", "state": ProviderAuthState.FAILED.value, "error": redact_secrets((proc.stderr or proc.stdout or "Claude CLI prompt failed.").strip())}

        return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "error": "Claude is not connected. Run `claude connect`."}

    @staticmethod
    def _default_stream_transport(
        url: str,
        headers: Dict[str, str],
        body: Dict[str, Any],
        timeout: float,
    ) -> Iterator[str]:
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", **headers},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw_line in resp:
                yield raw_line.decode("utf-8", errors="replace").rstrip("\r\n")

    def stream_respond(self, prompt: str, model: Optional[str] = None, timeout: float = 30.0) -> Iterator[str]:
        api_key, _ = self.get_api_key()
        if not api_key:
            raise ValueError("Anthropic API key is required for API streaming.")
        mdl = model or self.selected_model
        lines = self._stream_transport(
            f"{self.adapter.base_url}/messages",
            {"x-api-key": api_key, "anthropic-version": "2023-06-01"},
            {"model": mdl, "max_tokens": 1024, "messages": [{"role": "user", "content": prompt}], "stream": True},
            timeout,
        )
        for line in lines:
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            try:
                evt = json.loads(payload)
                if evt.get("type") == "content_block_delta":
                    delta = evt.get("delta") or {}
                    if delta.get("text"):
                        yield str(delta["text"])
            except Exception:
                continue

    def disconnect(self, account_id: Optional[str] = None) -> Dict[str, Any]:
        target = (account_id or self.get_active_account_id()).strip()
        if target:
            self.security.delete_secret(self.NAMESPACE, self._cred_key_for(target))
            (self._accounts_meta.get("accounts") or {}).pop(target, None)
            if self._accounts_meta.get("active_account") == target:
                rem = list((self._accounts_meta.get("accounts") or {}).keys())
                self._accounts_meta["active_account"] = rem[0] if rem else ""
            self._save_accounts_meta()
        else:
            self.security.delete_secret(self.NAMESPACE, self.KEY_NAME)
        self.cli.logout()
        rec = self.registry.disconnect("claude")
        return {"ok": True, "state": rec.state.value}
