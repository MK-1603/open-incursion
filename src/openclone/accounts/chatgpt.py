"""Official Sign in with ChatGPT (OAuth 2.0 + OIDC + PKCE + Dynamic Registration + Multi-Account)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import http.server
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

from src.openclone.accounts.browser import BrowserManager
from src.openclone.accounts.registry import (
    ProviderAuthState,
    UnifiedProviderRegistry,
    VerificationMilestones,
)
from src.openclone.accounts.security import (
    CredentialSecurityManager,
    _default_state_dir,
    get_or_create_host_id,
    redact_secrets,
)


OPENAI_AUTH_ISSUER = "https://auth.openai.com"
OPENAI_AUTHORIZE_URL = "https://auth.openai.com/api/accounts/authorize"
OPENAI_TOKEN_URL = "https://auth.openai.com/api/accounts/oauth/token"
OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"
OPENAI_MODELS_URL = "https://api.openai.com/v1/models"
OPENAI_RESOURCE_INDICATOR = "https://api.openai.com/v1"
DYNAMIC_AGENT_CLIENT_ID = "dynamic_agent_client"

IDENTITY_SCOPES: Tuple[str, ...] = ("openid", "profile", "email")
PLAN_USAGE_SCOPES: Tuple[str, ...] = (
    "openid",
    "profile",
    "email",
    "offline_access",
    "resource.invoke",
    "chatgpt.tokens.use.direct",
)

FormTransport = Callable[[str, Dict[str, str], float], Dict[str, Any]]
JsonTransport = Callable[[str, str, Dict[str, str], Optional[Dict[str, Any]], float], Dict[str, Any]]


def _default_form_transport(url: str, form_data: Dict[str, str], timeout: float = 15.0) -> Dict[str, Any]:
    encoded = urllib.parse.urlencode(form_data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"status_code": resp.status, "body": resp.read().decode("utf-8", errors="replace")}
    except urllib.error.HTTPError as exc:
        err_body = ""
        try:
            err_body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        return {"status_code": exc.code, "body": err_body, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        return {"status_code": 0, "error": str(exc)}


def _default_json_transport(
    method: str,
    url: str,
    headers: Dict[str, str],
    body: Optional[Dict[str, Any]],
    timeout: float = 20.0,
) -> Dict[str, Any]:
    data_bytes = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data_bytes, headers={"Content-Type": "application/json", **headers}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"status_code": resp.status, "body": resp.read().decode("utf-8", errors="replace")}
    except urllib.error.HTTPError as exc:
        err_body = ""
        try:
            err_body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        return {"status_code": exc.code, "body": err_body, "error": f"HTTP {exc.code}"}
    except Exception as exc:
        return {"status_code": 0, "error": str(exc)}


def _b64url_nopad(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def generate_pkce_pair() -> Tuple[str, str]:
    """Generate cryptographic PKCE code_verifier and S256 code_challenge."""
    verifier = _b64url_nopad(secrets.token_bytes(32))
    challenge = _b64url_nopad(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def decode_and_validate_id_token(
    id_token: str,
    *,
    expected_audience: str,
    expected_nonce: str,
    expected_issuer: str = OPENAI_AUTH_ISSUER,
    now_ts: Optional[float] = None,
) -> Tuple[bool, Dict[str, Any], str]:
    """Decode JWT ID token claims and validate iss, aud, exp, and nonce."""
    parts = (id_token or "").split(".")
    if len(parts) != 3:
        return False, {}, "Invalid ID token format (expected 3 JWT segments)."
    try:
        payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload_b64.encode("ascii")).decode("utf-8"))
    except Exception as exc:
        return False, {}, f"Failed to decode ID token payload: {exc}"

    iss = str(claims.get("iss", "")).rstrip("/")
    if iss != expected_issuer.rstrip("/"):
        return False, {}, f"ID token issuer mismatch: '{iss}'"

    aud = claims.get("aud")
    if expected_audience and expected_audience != DYNAMIC_AGENT_CLIENT_ID:
        if isinstance(aud, list):
            if expected_audience not in aud:
                return False, {}, "ID token audience mismatch."
        elif str(aud or "") != expected_audience:
            return False, {}, "ID token audience mismatch."
    elif not aud:
        return False, {}, "ID token missing audience claim."

    now = now_ts if now_ts is not None else time.time()
    exp = float(claims.get("exp", 0) or 0)
    if exp <= now:
        return False, {}, "ID token is expired."

    if expected_nonce:
        token_nonce = str(claims.get("nonce", ""))
        if not hmac.compare_digest(token_nonce, expected_nonce):
            return False, {}, "ID token nonce mismatch."

    return True, claims, ""


@dataclass
class LoopbackResult:
    code: str = ""
    state: str = ""
    client_id: str = ""
    error: str = ""
    error_description: str = ""


class LocalLoopbackListener:
    """Ephemeral 127.0.0.1 HTTP listener for OAuth authorization code callbacks."""

    def __init__(self, path: str = "/callback") -> None:
        self.path = path
        self._result = LoopbackResult()
        self._event = threading.Event()
        self._server: Optional[http.server.HTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self.port: int = 0

    def start(self) -> str:
        parent = self

        class _Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                parsed = urllib.parse.urlparse(self.path)
                if parsed.path != parent.path:
                    self.send_response(404)
                    self.end_headers()
                    return
                qs = urllib.parse.parse_qs(parsed.query)
                parent._result = LoopbackResult(
                    code=(qs.get("code") or [""])[0],
                    state=(qs.get("state") or [""])[0],
                    client_id=(qs.get("client_id") or [""])[0],
                    error=(qs.get("error") or [""])[0],
                    error_description=(qs.get("error_description") or [""])[0],
                )
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                if parent._result.error:
                    msg = "Authorization was denied or cancelled. You may close this tab."
                else:
                    msg = "OpenClone received the authorization callback. You may close this tab."
                self.wfile.write(f"<!doctype html><html><body><p>{msg}</p></body></html>".encode("utf-8"))
                parent._event.set()

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
        self.port = int(self._server.server_address[1])
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return f"http://127.0.0.1:{self.port}{self.path}"

    def wait(self, timeout: float = 120.0) -> Optional[LoopbackResult]:
        if self._event.wait(timeout=timeout):
            return self._result
        return None

    def stop(self) -> None:
        if self._server is not None:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None


class ChatGPTAuthManager:
    """Manages Sign in with ChatGPT OAuth 2.0 + OIDC + PKCE + Dynamic Registration + Multi-Account."""

    CREDENTIAL_NAMESPACE = "chatgpt"
    CREDENTIAL_KEY = "oauth_session"

    def __init__(
        self,
        *,
        client_id: Optional[str] = None,
        security: Optional[CredentialSecurityManager] = None,
        browser: Optional[BrowserManager] = None,
        registry: Optional[UnifiedProviderRegistry] = None,
        form_transport: Optional[FormTransport] = None,
        json_transport: Optional[JsonTransport] = None,
        state_dir: Optional[Path] = None,
    ) -> None:
        self._state_dir = state_dir or _default_state_dir()
        self.explicit_client_id = (client_id or os.environ.get("OPENCLONE_CHATGPT_CLIENT_ID", "")).strip()
        self.security = security or CredentialSecurityManager(state_dir=self._state_dir)
        self.browser = browser or BrowserManager()
        self.registry = registry or UnifiedProviderRegistry(
            state_file=self._state_dir / "providers_state.json"
        )
        self._form_transport = form_transport or _default_form_transport
        self._json_transport = json_transport or _default_json_transport
        self.host_id = os.environ.get("OPENCLONE_CHATGPT_HOST_ID", "").strip() or get_or_create_host_id(state_dir=self._state_dir)
        self._accounts_file = self._state_dir / "chatgpt_accounts.json"
        self._accounts_meta: Dict[str, Any] = {"active_account": "", "accounts": {}}
        self._load_accounts_meta()
        self._usage_stats: Dict[str, Any] = {"requests": 0, "limit_hits": 0, "last_error": ""}

    @property
    def client_id(self) -> str:
        """Return explicit client ID, active account's issued client ID, or dynamic_agent_client."""
        if self.explicit_client_id:
            return self.explicit_client_id
        active = self.get_active_account_id()
        if active:
            issued = str((self._accounts_meta.get("accounts") or {}).get(active, {}).get("issued_client_id", "")).strip()
            if issued:
                return issued
        return DYNAMIC_AGENT_CLIENT_ID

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
        return f"{self.CREDENTIAL_KEY}:{aid}" if aid else self.CREDENTIAL_KEY

    def _get_active_session(self) -> Tuple[Optional[Dict[str, Any]], str]:
        aid = self.get_active_account_id()
        if aid:
            sess, src = self.security.get_json_secret(self.CREDENTIAL_NAMESPACE, self._cred_key_for(aid))
            if sess:
                return sess, src
        return self.security.get_json_secret(self.CREDENTIAL_NAMESPACE, self.CREDENTIAL_KEY)

    def build_authorization_request(
        self,
        *,
        redirect_uri: str,
        request_plan_usage: bool = False,
        use_dynamic_registration: bool = True,
    ) -> Dict[str, str]:
        verifier, challenge = generate_pkce_pair()
        state = _b64url_nopad(secrets.token_bytes(24))
        nonce = _b64url_nopad(secrets.token_bytes(24))
        scopes = PLAN_USAGE_SCOPES if request_plan_usage else IDENTITY_SCOPES
        cid = self.explicit_client_id or (DYNAMIC_AGENT_CLIENT_ID if use_dynamic_registration else self.client_id)
        ext_host = self.host_id if self.host_id.startswith("urn:") else f"urn:uuid:{self.host_id}"
        params: Dict[str, str] = {
            "response_type": "code",
            "client_id": cid,
            "redirect_uri": redirect_uri,
            "scope": " ".join(scopes),
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "ext_agent_host_id": ext_host,
            "agent_name_hint": "OpenClone",
        }
        if request_plan_usage:
            params["resource"] = OPENAI_RESOURCE_INDICATOR
        url = f"{OPENAI_AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"
        return {
            "url": url,
            "client_id": cid,
            "state": state,
            "nonce": nonce,
            "code_verifier": verifier,
            "redirect_uri": redirect_uri,
            "scopes": " ".join(scopes),
        }

    def exchange_and_verify(
        self,
        *,
        code: str,
        returned_state: str,
        expected_state: str,
        expected_nonce: str,
        code_verifier: str,
        redirect_uri: str,
        browser_opened: bool = True,
        issued_client_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not returned_state or not hmac.compare_digest(returned_state, expected_state):
            self.registry.update(
                "chatgpt",
                state=ProviderAuthState.FAILED,
                milestones=VerificationMilestones(browser_opened=browser_opened),
                last_error="OAuth state mismatch.",
            )
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": "OAuth state mismatch."}

        exchange_client_id = (issued_client_id or self.explicit_client_id or DYNAMIC_AGENT_CLIENT_ID).strip()
        resp = self._form_transport(
            OPENAI_TOKEN_URL,
            {
                "grant_type": "authorization_code",
                "client_id": exchange_client_id,
                "code": code,
                "redirect_uri": redirect_uri,
                "code_verifier": code_verifier,
            },
            15.0,
        )
        status_code = int(resp.get("status_code", 0))
        if not (200 <= status_code < 300):
            err = redact_secrets(str(resp.get("error") or resp.get("body") or "Token exchange failed."))
            st = ProviderAuthState.NOT_AUTHORIZED if status_code in (401, 403) else ProviderAuthState.FAILED
            self.registry.update(
                "chatgpt",
                state=st,
                milestones=VerificationMilestones(browser_opened=browser_opened),
                last_error=err,
            )
            return {"ok": False, "state": st.value, "error": err}

        try:
            tok_data = json.loads(resp.get("body") or "{}")
        except Exception as exc:
            self.registry.update("chatgpt", state=ProviderAuthState.FAILED, last_error=str(exc))
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": f"Invalid token JSON: {exc}"}

        id_token = str(tok_data.get("id_token", ""))
        ok_id, claims, id_err = decode_and_validate_id_token(
            id_token,
            expected_audience=exchange_client_id,
            expected_nonce=expected_nonce,
        )
        if not ok_id:
            self.registry.update("chatgpt", state=ProviderAuthState.FAILED, last_error=id_err)
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": id_err}

        # Retain issued client_id (distinct from dynamic_agent_client)
        aud = claims.get("aud")
        resolved_issued_id = issued_client_id or (
            aud[0] if isinstance(aud, list) and aud else (str(aud) if aud else exchange_client_id)
        )
        if resolved_issued_id == DYNAMIC_AGENT_CLIENT_ID and tok_data.get("client_id"):
            resolved_issued_id = str(tok_data["client_id"])

        granted_scopes = [s for s in str(tok_data.get("scope", "")).split() if s]
        plan_usage_granted = (
            "chatgpt.tokens.use.direct" in granted_scopes and "resource.invoke" in granted_scopes
        )
        expires_in = int(tok_data.get("expires_in", 3600) or 3600)
        account_sub = str(claims.get("sub", ""))
        account_email = str(claims.get("email", ""))
        account_name = str(claims.get("name", ""))
        account_id = account_email or account_sub or "default"

        session_payload = {
            "account_id": account_id,
            "issued_client_id": resolved_issued_id,
            "access_token": str(tok_data.get("access_token", "")),
            "refresh_token": str(tok_data.get("refresh_token", "")),
            "id_token": id_token,
            "scopes": granted_scopes,
            "expires_at": time.time() + expires_in,
            "account_sub": account_sub,
            "account_email": account_email,
            "account_name": account_name,
            "plan_usage_granted": plan_usage_granted,
        }
        storage_info = self.security.set_json_secret(
            self.CREDENTIAL_NAMESPACE,
            self._cred_key_for(account_id),
            session_payload,
        )

        self._accounts_meta["active_account"] = account_id
        self._accounts_meta.setdefault("accounts", {})[account_id] = {
            "account_id": account_id,
            "email": account_email,
            "name": account_name,
            "sub": account_sub,
            "issued_client_id": resolved_issued_id if resolved_issued_id != DYNAMIC_AGENT_CLIENT_ID else "",
            "plan_usage_granted": plan_usage_granted,
            "scopes": granted_scopes,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self._save_accounts_meta()

        account_label = account_email or account_name or account_sub
        self.registry.update(
            "chatgpt",
            state=ProviderAuthState.CONNECTED,
            account_label=account_label,
            scopes=granted_scopes,
            milestones=VerificationMilestones(
                browser_opened=browser_opened,
                account_authenticated=True,
                permissions_granted=plan_usage_granted,
                provider_connected=True,
                model_inference_verified=False,
            ),
            last_error="",
        )
        return {
            "ok": True,
            "state": ProviderAuthState.CONNECTED.value,
            "account": account_label,
            "account_id": account_id,
            "issued_client_id": resolved_issued_id,
            "granted_scopes": granted_scopes,
            "plan_usage_granted": plan_usage_granted,
            "storage_backend": storage_info["backend"],
            "storage_warning": storage_info["warning"],
        }

    def _restore_existing_session_state(self, existing_sess: Optional[Dict[str, Any]], err: str) -> None:
        """Preserve valid stored credentials in registry state if a reconnect attempt fails."""
        if not existing_sess:
            return
        label = str(existing_sess.get("account_email") or existing_sess.get("account_name") or existing_sess.get("account_id") or "")
        scopes = list(existing_sess.get("scopes") or [])
        plan_ok = bool(existing_sess.get("plan_usage_granted", False))
        self.registry.update(
            "chatgpt",
            state=ProviderAuthState.CONNECTED,
            account_label=label,
            scopes=scopes,
            milestones=VerificationMilestones(
                browser_opened=True,
                account_authenticated=True,
                permissions_granted=plan_ok,
                provider_connected=True,
            ),
            last_error=err,
        )

    def connect(
        self,
        *,
        request_plan_usage: bool = False,
        timeout: float = 120.0,
        callback_override: Optional[LoopbackResult] = None,
    ) -> Dict[str, Any]:
        existing_sess, _ = self._get_active_session()
        listener = LocalLoopbackListener()
        redirect_uri = listener.start()
        try:
            auth_req = self.build_authorization_request(
                redirect_uri=redirect_uri,
                request_plan_usage=request_plan_usage,
                use_dynamic_registration=not bool(self.explicit_client_id),
            )
            self.registry.update("chatgpt", state=ProviderAuthState.AUTHENTICATING, last_error="")
            launch_res = self.browser.open_auth_url(auth_req["url"])
            browser_opened = bool(launch_res.get("ok"))

            if callback_override is None and not browser_opened:
                err = str(launch_res.get("error") or "Failed to launch browser for ChatGPT authorization.")
                if existing_sess:
                    self._restore_existing_session_state(existing_sess, err)
                else:
                    self.registry.update(
                        "chatgpt",
                        state=ProviderAuthState.FAILED,
                        milestones=VerificationMilestones(browser_opened=False),
                        last_error=err,
                    )
                return {"ok": False, "state": ProviderAuthState.FAILED.value, "browser_opened": False, "error": err}

            cb = callback_override if callback_override is not None else listener.wait(timeout=timeout)
            if cb is None:
                err = "Authorization timed out waiting for callback."
                if existing_sess:
                    self._restore_existing_session_state(existing_sess, err)
                else:
                    self.registry.update("chatgpt", state=ProviderAuthState.FAILED, milestones=VerificationMilestones(browser_opened=browser_opened), last_error="Authorization timed out.")
                return {"ok": False, "state": ProviderAuthState.FAILED.value, "browser_opened": browser_opened, "error": err}
            if cb.error:
                err = redact_secrets(cb.error_description or cb.error)
                if existing_sess:
                    self._restore_existing_session_state(existing_sess, err)
                else:
                    self.registry.update(
                        "chatgpt",
                        state=ProviderAuthState.NOT_AUTHORIZED,
                        milestones=VerificationMilestones(browser_opened=browser_opened),
                        last_error=err,
                    )
                return {"ok": False, "state": ProviderAuthState.NOT_AUTHORIZED.value, "browser_opened": browser_opened, "error": err}

            return self.exchange_and_verify(
                code=cb.code,
                returned_state=cb.state,
                expected_state=auth_req["state"],
                expected_nonce=auth_req["nonce"],
                code_verifier=auth_req["code_verifier"],
                redirect_uri=redirect_uri,
                browser_opened=browser_opened,
                issued_client_id=cb.client_id or None,
            )
        except KeyboardInterrupt:
            if existing_sess:
                self._restore_existing_session_state(existing_sess, "Authorization cancelled by user.")
            else:
                self.registry.update(
                    "chatgpt",
                    state=ProviderAuthState.NOT_CONFIGURED,
                    last_error="Authorization cancelled by user.",
                )
            raise
        finally:
            listener.stop()

    def list_accounts(self) -> List[Dict[str, Any]]:
        active = self.get_active_account_id()
        out: List[Dict[str, Any]] = []
        for aid, meta in (self._accounts_meta.get("accounts") or {}).items():
            item = dict(meta)
            item["active"] = (aid == active)
            out.append(item)
        return out

    def switch_account(self, account_id: str) -> Dict[str, Any]:
        aid = account_id.strip()
        accounts = self._accounts_meta.get("accounts") or {}
        if aid not in accounts:
            return {"ok": False, "error": f"Account '{account_id}' not found."}
        sess, _ = self.security.get_json_secret(self.CREDENTIAL_NAMESPACE, self._cred_key_for(aid))
        if not sess:
            return {"ok": False, "error": f"Stored credentials for '{aid}' are missing; reconnect this account."}
        self._accounts_meta["active_account"] = aid
        self._save_accounts_meta()
        meta = accounts[aid]
        self.registry.update(
            "chatgpt",
            state=ProviderAuthState.CONNECTED,
            account_label=str(meta.get("email") or aid),
            scopes=list(meta.get("scopes") or []),
            milestones=VerificationMilestones(
                browser_opened=True,
                account_authenticated=True,
                permissions_granted=bool(meta.get("plan_usage_granted", False)),
                provider_connected=True,
            ),
            last_error="",
        )
        return {"ok": True, "active_account": aid}

    def refresh_tokens(self) -> Dict[str, Any]:
        sess, _ = self._get_active_session()
        if not sess or not sess.get("refresh_token"):
            self.registry.update("chatgpt", state=ProviderAuthState.EXPIRED, last_error="No refresh token available.")
            return {"ok": False, "state": ProviderAuthState.EXPIRED.value, "error": "No refresh token available."}

        cid = str(sess.get("issued_client_id") or self.client_id)
        resp = self._form_transport(
            OPENAI_TOKEN_URL,
            {
                "grant_type": "refresh_token",
                "client_id": cid,
                "refresh_token": str(sess["refresh_token"]),
            },
            15.0,
        )
        code = int(resp.get("status_code", 0))
        if not (200 <= code < 300):
            err = redact_secrets(str(resp.get("error") or resp.get("body") or "Token refresh failed."))
            self.registry.update("chatgpt", state=ProviderAuthState.EXPIRED, last_error=err)
            return {"ok": False, "state": ProviderAuthState.EXPIRED.value, "error": err}

        tok = json.loads(resp.get("body") or "{}")
        sess["access_token"] = str(tok.get("access_token") or sess["access_token"])
        if tok.get("refresh_token"):
            sess["refresh_token"] = str(tok["refresh_token"])
        sess["expires_at"] = time.time() + int(tok.get("expires_in", 3600) or 3600)
        self.security.set_json_secret(
            self.CREDENTIAL_NAMESPACE,
            self._cred_key_for(sess.get("account_id")),
            sess,
        )
        self.registry.update("chatgpt", state=ProviderAuthState.CONNECTED, last_error="")
        return {"ok": True, "state": ProviderAuthState.CONNECTED.value}

    def status(self) -> Dict[str, Any]:
        sess, source = self._get_active_session()
        rec = self.registry.get("chatgpt")
        if not sess:
            return {
                "provider": "chatgpt",
                "state": rec.state.value,
                "account": rec.account_label,
                "active_account": self.get_active_account_id(),
                "accounts_count": len(self._accounts_meta.get("accounts") or {}),
                "plan_usage_granted": False,
                "milestones": rec.to_dict()["milestones"],
                "host_id": self.host_id,
                "credential_source": source,
            }
        expired = float(sess.get("expires_at", 0) or 0) <= time.time()
        state = ProviderAuthState.EXPIRED if expired else ProviderAuthState.CONNECTED
        return {
            "provider": "chatgpt",
            "state": state.value,
            "account": sess.get("account_email") or sess.get("account_sub") or "",
            "active_account": sess.get("account_id") or self.get_active_account_id(),
            "accounts_count": len(self._accounts_meta.get("accounts") or {}),
            "issued_client_id": sess.get("issued_client_id", ""),
            "scopes": sess.get("scopes", []),
            "plan_usage_granted": bool(sess.get("plan_usage_granted", False)),
            "milestones": rec.to_dict()["milestones"],
            "host_id": self.host_id,
            "credential_source": source,
        }

    def list_models(self) -> Dict[str, Any]:
        sess, _ = self._get_active_session()
        if not sess:
            return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "models": [], "error": "ChatGPT account is not connected."}
        if not sess.get("plan_usage_granted"):
            return {
                "ok": False,
                "state": ProviderAuthState.NOT_AUTHORIZED.value,
                "models": [],
                "error": "Identity is signed in, but ChatGPT plan usage (chatgpt.tokens.use.direct) is not granted. Use `chatgpt connect --plan-usage` or configure `openai connect`.",
            }
        resp = self._json_transport(
            "GET",
            OPENAI_MODELS_URL,
            {"Authorization": f"Bearer {sess['access_token']}"},
            None,
            15.0,
        )
        code = int(resp.get("status_code", 0))
        if not (200 <= code < 300):
            err = redact_secrets(str(resp.get("error") or resp.get("body") or "Failed to discover models."))
            return {"ok": False, "state": ProviderAuthState.NOT_AUTHORIZED.value if code in (401, 403) else ProviderAuthState.FAILED.value, "models": [], "error": err}
        try:
            data = json.loads(resp.get("body") or "{}")
            models = [m["id"] for m in data.get("data", []) if isinstance(m, dict) and m.get("id")]
            return {"ok": True, "state": ProviderAuthState.CONNECTED.value, "models": models}
        except Exception as exc:
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "models": [], "error": str(exc)}

    def test_inference(self, prompt: str = "Reply with OK.", model: str = "gpt-4.1-mini") -> Dict[str, Any]:
        sess, _ = self._get_active_session()
        if not sess:
            return {"ok": False, "state": ProviderAuthState.NOT_CONFIGURED.value, "error": "ChatGPT account is not connected."}
        if not sess.get("plan_usage_granted"):
            self.registry.update(
                "chatgpt",
                state=ProviderAuthState.NOT_AUTHORIZED,
                milestones=VerificationMilestones(
                    browser_opened=True,
                    account_authenticated=True,
                    permissions_granted=False,
                    provider_connected=True,
                    model_inference_verified=False,
                ),
                last_error="Plan usage permission (chatgpt.tokens.use.direct) not granted.",
            )
            return {
                "ok": False,
                "state": ProviderAuthState.NOT_AUTHORIZED.value,
                "error": "Identity is authenticated, but ChatGPT plan usage permission (chatgpt.tokens.use.direct) was not granted.",
            }

        self._usage_stats["requests"] += 1
        resp = self._json_transport(
            "POST",
            OPENAI_RESPONSES_URL,
            {"Authorization": f"Bearer {sess['access_token']}"},
            {"model": model, "input": prompt},
            20.0,
        )
        code = int(resp.get("status_code", 0))
        if code == 429:
            self._usage_stats["limit_hits"] += 1
            err = "ChatGPT plan usage limit reached (HTTP 429)."
            self._usage_stats["last_error"] = err
            return {"ok": False, "state": ProviderAuthState.CONNECTED.value, "rate_limited": True, "error": err}
        if code in (401, 403):
            err = redact_secrets(str(resp.get("error") or resp.get("body") or "Unauthorized"))
            self.registry.update("chatgpt", state=ProviderAuthState.NOT_AUTHORIZED, last_error=err)
            return {"ok": False, "state": ProviderAuthState.NOT_AUTHORIZED.value, "error": err}
        if not (200 <= code < 300):
            err = redact_secrets(str(resp.get("error") or resp.get("body") or "Request failed"))
            return {"ok": False, "state": ProviderAuthState.FAILED.value, "error": err}

        self.registry.update(
            "chatgpt",
            state=ProviderAuthState.CONNECTED,
            milestones=VerificationMilestones(
                browser_opened=True,
                account_authenticated=True,
                permissions_granted=True,
                provider_connected=True,
                model_inference_verified=True,
            ),
            last_error="",
        )
        return {"ok": True, "state": ProviderAuthState.CONNECTED.value, "model": model, "response": resp.get("body", "")}

    def get_usage(self) -> Dict[str, Any]:
        st = self.status()
        return {
            "provider": "chatgpt",
            "account": st.get("account", ""),
            "plan_usage_granted": st.get("plan_usage_granted", False),
            "requests": self._usage_stats["requests"],
            "limit_hits": self._usage_stats["limit_hits"],
            "last_error": self._usage_stats["last_error"],
        }

    def disconnect(self, account_id: Optional[str] = None) -> Dict[str, Any]:
        target = (account_id or self.get_active_account_id()).strip()
        if target:
            self.security.delete_secret(self.CREDENTIAL_NAMESPACE, self._cred_key_for(target))
            (self._accounts_meta.get("accounts") or {}).pop(target, None)
            if self._accounts_meta.get("active_account") == target:
                remaining = list((self._accounts_meta.get("accounts") or {}).keys())
                self._accounts_meta["active_account"] = remaining[0] if remaining else ""
            self._save_accounts_meta()
        else:
            self.security.delete_secret(self.CREDENTIAL_NAMESPACE, self.CREDENTIAL_KEY)

        if not (self._accounts_meta.get("accounts") or {}):
            rec = self.registry.disconnect("chatgpt")
            return {"ok": True, "state": rec.state.value}
        next_id = self.get_active_account_id()
        return {"ok": True, "state": ProviderAuthState.CONNECTED.value, "active_account": next_id}
