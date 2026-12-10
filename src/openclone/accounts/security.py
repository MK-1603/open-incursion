"""Secure Credential Storage, Secret Redaction, and Host ID Management."""
from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes
import json
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


def _mask_secret(secret: Optional[str]) -> str:
    if not secret:
        return "[NOT_SET]"
    s = secret.strip()
    if len(s) <= 8:
        return "****"
    return f"{s[:4]}...{s[-4:]}"


SERVICE_PREFIX = "openclone-account"

_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{10,}"),
    re.compile(r"ghp_[A-Za-z0-9]{10,}"),
    re.compile(r"gho_[A-Za-z0-9]{10,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{10,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9._-]{10,}", re.IGNORECASE),
)


def redact_secrets(text: str, extra_secrets: Optional[Tuple[str, ...]] = None) -> str:
    """Redact known token formats and any explicit secret values from logs or errors."""
    if not text:
        return ""
    out = text
    for pat in _SECRET_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    if extra_secrets:
        for sec in extra_secrets:
            if sec and len(sec) >= 6:
                out = out.replace(sec, _mask_secret(sec))
    return out


def _default_state_dir() -> Path:
    env_dir = os.environ.get("OPENCLONE_STATE_DIR", "").strip()
    if env_dir:
        return Path(env_dir)
    primary = Path.home() / ".openclone"
    try:
        primary.mkdir(parents=True, exist_ok=True)
        return primary
    except OSError:
        return Path.cwd() / ".openclone"


def get_or_create_host_id(state_dir: Optional[Path] = None) -> str:
    """Return a persistent, non-secret installation host UUID."""
    base = state_dir or _default_state_dir()
    host_file = base / "host.json"
    if host_file.exists():
        try:
            data = json.loads(host_file.read_text(encoding="utf-8"))
            hid = str(data.get("host_id", "")).strip()
            if hid:
                return hid
        except Exception:
            pass
    hid = str(uuid.uuid4())
    try:
        base.mkdir(parents=True, exist_ok=True)
        host_file.write_text(json.dumps({"host_id": hid}, indent=2), encoding="utf-8")
    except OSError:
        pass
    return hid


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", ctypes.wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _dpapi_protect(plaintext: bytes) -> Optional[bytes]:
    if sys.platform != "win32":
        return None
    try:
        crypt32 = ctypes.windll.crypt32  # type: ignore[attr-defined]
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        in_buf = ctypes.create_string_buffer(plaintext, len(plaintext))
        in_blob = _DATA_BLOB(len(plaintext), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
        out_blob = _DATA_BLOB()
        if not crypt32.CryptProtectData(ctypes.byref(in_blob), "OpenClone", None, None, None, 0, ctypes.byref(out_blob)):
            return None
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return None


def _dpapi_unprotect(ciphertext: bytes) -> Optional[bytes]:
    if sys.platform != "win32":
        return None
    try:
        crypt32 = ctypes.windll.crypt32  # type: ignore[attr-defined]
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        in_buf = ctypes.create_string_buffer(ciphertext, len(ciphertext))
        in_blob = _DATA_BLOB(len(ciphertext), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
        out_blob = _DATA_BLOB()
        if not crypt32.CryptUnprotectData(ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)):
            return None
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return None


class CredentialSecurityManager:
    """Stores and retrieves secrets via OS keyring, Windows DPAPI vault, env vars, or session memory.

    Never writes plaintext secrets to ordinary JSON configuration files.
    """

    def __init__(
        self,
        keyring_backend: Optional[object] = None,
        state_dir: Optional[Path] = None,
        enable_dpapi: bool = True,
    ) -> None:
        self._state_dir = state_dir or _default_state_dir()
        self._vault_dir = self._state_dir / "vault"
        self._enable_dpapi = enable_dpapi
        self._session_store: Dict[str, str] = {}
        self._keyring = keyring_backend
        if self._keyring is None:
            try:
                import keyring  # type: ignore

                self._keyring = keyring
            except Exception:
                self._keyring = None

    def backend_summary(self) -> Dict[str, Any]:
        """Describe active secure storage backends without exposing secrets."""
        keyring_available = self._keyring is not None
        dpapi_available = sys.platform == "win32" and self._enable_dpapi
        if keyring_available:
            primary = "os-keyring"
            warning = ""
        elif dpapi_available:
            primary = "windows-dpapi"
            warning = ""
        else:
            primary = "session-memory"
            warning = (
                "OS keyring is unavailable; secrets are held in session memory only "
                "or must be supplied via environment variables."
            )
        return {
            "primary_backend": primary,
            "keyring_available": keyring_available,
            "dpapi_available": dpapi_available,
            "warning": warning,
        }

    def _dpapi_path(self, namespace: str, key: str) -> Path:
        safe = re.sub(r"[^a-zA-Z0-9._-]", "_", f"{namespace}__{key}")
        return self._vault_dir / f"{safe}.dpapi"

    def set_secret(self, namespace: str, key: str, value: str) -> Dict[str, str]:
        clean = value.strip()
        if not clean:
            raise ValueError("Secret value cannot be empty.")
        full_key = f"{namespace}:{key}"
        service = f"{SERVICE_PREFIX}:{namespace}"

        if self._keyring is not None:
            try:
                self._keyring.set_password(service, key, clean)  # type: ignore[attr-defined]
                self._session_store[full_key] = clean
                return {"backend": "os-keyring", "warning": ""}
            except Exception:
                pass

        if self._enable_dpapi and sys.platform == "win32":
            protected = _dpapi_protect(clean.encode("utf-8"))
            if protected is not None:
                self._vault_dir.mkdir(parents=True, exist_ok=True)
                self._dpapi_path(namespace, key).write_text(
                    base64.b64encode(protected).decode("ascii"),
                    encoding="utf-8",
                )
                self._session_store[full_key] = clean
                return {"backend": "windows-dpapi", "warning": ""}

        self._session_store[full_key] = clean
        return {
            "backend": "session-memory",
            "warning": "No OS credential store available; secret kept in memory for this session only.",
        }

    def get_secret(
        self,
        namespace: str,
        key: str,
        env_vars: Tuple[str, ...] = (),
    ) -> Tuple[Optional[str], str]:
        full_key = f"{namespace}:{key}"
        if full_key in self._session_store and self._session_store[full_key]:
            return self._session_store[full_key], "session-memory"

        for env_var in env_vars:
            val = os.environ.get(env_var, "").strip()
            if val:
                return val, f"env:{env_var}"

        service = f"{SERVICE_PREFIX}:{namespace}"
        if self._keyring is not None:
            try:
                val = self._keyring.get_password(service, key)  # type: ignore[attr-defined]
                if val and val.strip():
                    return val.strip(), "os-keyring"
            except Exception:
                pass

        if self._enable_dpapi and sys.platform == "win32":
            dpapi_file = self._dpapi_path(namespace, key)
            if dpapi_file.exists():
                try:
                    raw = base64.b64decode(dpapi_file.read_text(encoding="utf-8").strip())
                    plain = _dpapi_unprotect(raw)
                    if plain:
                        return plain.decode("utf-8"), "windows-dpapi"
                except Exception:
                    pass

        return None, "none"

    def delete_secret(self, namespace: str, key: str) -> bool:
        full_key = f"{namespace}:{key}"
        removed = False
        if full_key in self._session_store:
            del self._session_store[full_key]
            removed = True

        service = f"{SERVICE_PREFIX}:{namespace}"
        if self._keyring is not None:
            try:
                self._keyring.delete_password(service, key)  # type: ignore[attr-defined]
                removed = True
            except Exception:
                pass

        dpapi_file = self._dpapi_path(namespace, key)
        if dpapi_file.exists():
            try:
                dpapi_file.unlink()
                removed = True
            except Exception:
                pass

        return removed

    def set_json_secret(self, namespace: str, key: str, payload: Dict[str, Any]) -> Dict[str, str]:
        return self.set_secret(namespace, key, json.dumps(payload))

    def get_json_secret(self, namespace: str, key: str) -> Tuple[Optional[Dict[str, Any]], str]:
        raw, source = self.get_secret(namespace, key)
        if not raw:
            return None, source
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data, source
        except Exception:
            pass
        return None, "none"
