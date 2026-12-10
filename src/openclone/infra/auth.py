"""Authentication & Authorization Intelligence Engine for OpenClone 3.1."""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from typing import Any, Dict, List, Optional, Set


class AuthProviderRegistry:
    PROVIDERS = {
        "better-auth": {"name": "Better Auth", "type": "self-hosted", "default_db": "postgresql+drizzle", "mfa": True},
        "supabase-auth": {"name": "Supabase Auth", "type": "managed", "default_db": "postgresql", "mfa": True},
        "clerk": {"name": "Clerk", "type": "managed", "default_db": "hosted", "mfa": True},
        "auth0": {"name": "Auth0", "type": "managed", "default_db": "hosted", "mfa": True},
        "firebase-auth": {"name": "Firebase Authentication", "type": "managed", "default_db": "hosted", "mfa": True},
        "custom": {"name": "Custom Auth Adapter", "type": "self-hosted", "default_db": "any", "mfa": False},
    }

    def list_all(self) -> List[Dict[str, Any]]:
        return [{"id": k, **v} for k, v in self.PROVIDERS.items()]

    def recommend(self, self_hosted: bool = True) -> str:
        return "better-auth" if self_hosted else "supabase-auth"


class AuthAdapterRegistry:
    def __init__(self) -> None:
        self.providers = AuthProviderRegistry()


class RBACEngine:
    ROLE_PERMISSIONS: Dict[str, Set[str]] = {
        "owner": {"org:read", "org:write", "org:delete", "billing:manage", "member:invite", "resource:read", "resource:write"},
        "admin": {"org:read", "org:write", "member:invite", "resource:read", "resource:write"},
        "member": {"org:read", "resource:read", "resource:write"},
        "viewer": {"org:read", "resource:read"},
    }

    def has_permission(self, role: str, permission: str) -> bool:
        return permission in self.ROLE_PERMISSIONS.get(role.lower(), set())


class PermissionEngine:
    def __init__(self, rbac: Optional[RBACEngine] = None) -> None:
        self.rbac = rbac or RBACEngine()

    def authorize(
        self,
        *,
        actor_id: str,
        actor_org: str,
        actor_role: str,
        resource_owner_id: str,
        resource_org: str,
        permission: str,
    ) -> Dict[str, Any]:
        # Enforce tenant isolation server-side
        if actor_org != resource_org:
            return {"allowed": False, "reason": "CROSS_TENANT_ACCESS_DENIED"}
        if not self.rbac.has_permission(actor_role, permission):
            return {"allowed": False, "reason": f"VERTICAL_PRIVILEGE_DENIED: role '{actor_role}' lacks '{permission}'"}
        if actor_role not in ("owner", "admin") and actor_id != resource_owner_id and ":write" in permission:
            return {"allowed": False, "reason": "HORIZONTAL_PRIVILEGE_DENIED: cannot mutate another user's private resource"}
        return {"allowed": True, "reason": "AUTHORIZED"}


class SessionManager:
    def __init__(self) -> None:
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def create(self, user_id: str, org_id: str, role: str, ttl_seconds: int = 3600) -> Dict[str, Any]:
        sid = secrets.token_urlsafe(24)
        rec = {
            "session_id": sid,
            "user_id": user_id,
            "org_id": org_id,
            "role": role,
            "expires_at": time.time() + ttl_seconds,
            "revoked": False,
        }
        self._sessions[sid] = rec
        return rec

    def validate(self, session_id: str) -> Dict[str, Any]:
        rec = self._sessions.get(session_id)
        if not rec or rec["revoked"] or time.time() > rec["expires_at"]:
            return {"valid": False}
        return {"valid": True, "session": rec}

    def revoke(self, session_id: str) -> bool:
        if session_id in self._sessions:
            self._sessions[session_id]["revoked"] = True
            return True
        return False


class OAuthManager:
    PROVIDERS = ("google", "github")

    @staticmethod
    def status() -> Dict[str, Any]:
        return {
            "google": bool(os.environ.get("GOOGLE_CLIENT_ID") and os.environ.get("GOOGLE_CLIENT_SECRET")),
            "github": bool(os.environ.get("GITHUB_CLIENT_ID") and os.environ.get("GITHUB_CLIENT_SECRET")),
        }


class AuthenticationManager:
    def __init__(self) -> None:
        self._users: Dict[str, Dict[str, Any]] = {}
        self.sessions = SessionManager()
        self.audit_log: List[Dict[str, Any]] = []
        self._failed_attempts: Dict[str, int] = {}

    @staticmethod
    def _hash_password(password: str, salt: str) -> str:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()

    def register_user(self, email: str, password: str, org_id: str = "default", role: str = "member") -> Dict[str, Any]:
        salt = secrets.token_hex(8)
        uid = f"usr-{secrets.token_hex(6)}"
        self._users[email.lower()] = {
            "user_id": uid,
            "email": email.lower(),
            "salt": salt,
            "pw_hash": self._hash_password(password, salt),
            "org_id": org_id,
            "role": role,
            "verified": False,
        }
        return {"user_id": uid, "email": email.lower(), "org_id": org_id, "role": role}

    def login(self, email: str, password: str) -> Dict[str, Any]:
        key = email.lower()
        if self._failed_attempts.get(key, 0) >= 5:
            return {"ok": False, "error": "RATE_LIMITED: Too many failed login attempts."}
        user = self._users.get(key)
        if not user or not hmac.compare_digest(self._hash_password(password, user["salt"]), user["pw_hash"]):
            self._failed_attempts[key] = self._failed_attempts.get(key, 0) + 1
            self.audit_log.append({"event": "login_failed", "email": key, "timestamp": time.time()})
            return {"ok": False, "error": "INVALID_CREDENTIALS"}
        self._failed_attempts[key] = 0
        sess = self.sessions.create(user["user_id"], user["org_id"], user["role"])
        self.audit_log.append({"event": "login_success", "user_id": user["user_id"], "timestamp": time.time()})
        return {"ok": True, "session": sess}


class AuthorizationManager:
    def __init__(self) -> None:
        self.perms = PermissionEngine()

    def check(self, **kwargs: Any) -> Dict[str, Any]:
        return self.perms.authorize(**kwargs)


class AuthenticationSecurityAuditor:
    @staticmethod
    def audit() -> Dict[str, Any]:
        return {
            "pbkdf2_iterations": 100_000,
            "cookie_flags_required": ["HttpOnly", "Secure", "SameSite=Lax"],
            "rate_limiting_enabled": True,
            "server_side_rbac": True,
        }


class AuthenticationTestEngine:
    """Verifies horizontal, vertical, and cross-tenant privilege escalation boundaries."""

    @staticmethod
    def run_escalation_checks() -> Dict[str, Any]:
        perms = PermissionEngine()
        vertical = perms.authorize(
            actor_id="u1", actor_org="org-a", actor_role="viewer",
            resource_owner_id="u1", resource_org="org-a", permission="org:delete",
        )
        horizontal = perms.authorize(
            actor_id="u1", actor_org="org-a", actor_role="member",
            resource_owner_id="u2", resource_org="org-a", permission="resource:write",
        )
        cross_tenant = perms.authorize(
            actor_id="u1", actor_org="org-a", actor_role="owner",
            resource_owner_id="u3", resource_org="org-b", permission="resource:read",
        )
        passed = (not vertical["allowed"]) and (not horizontal["allowed"]) and (not cross_tenant["allowed"])
        return {
            "passed": passed,
            "vertical_blocked": not vertical["allowed"],
            "horizontal_blocked": not horizontal["allowed"],
            "cross_tenant_blocked": not cross_tenant["allowed"],
        }
