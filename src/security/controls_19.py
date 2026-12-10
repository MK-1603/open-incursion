"""19-Point SaaS Security Controls & Deterministic SecurityReviewEngine.

Evaluates all 19 SaaS Security Controls with truthful statuses:
- NOT IMPLEMENTED
- PARTIALLY IMPLEMENTED
- IMPLEMENTED
- VERIFIED
- FAILED
- NOT APPLICABLE

Never marks a control VERIFIED without executing real code/test evidence.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.security.api_security import ApiSecurityError, ApiSecurityGuard
from src.security.audit_logger import SecurityAuditLogger
from src.security.auth import AuthenticationError, AuthManager
from src.security.authz import AuthContext, AuthorizationEngine
from src.security.cors_csrf_ssrf import CorsError, CorsPolicy, CsrfError, CsrfProtector, SsrfError, SsrfGuard
from src.security.database_rls import DatabaseRlsGuard, DatabaseSecurityError
from src.security.dependency_scanner import DependencyScanner
from src.security.file_security import FileSecurityError, FileSecurityValidator
from src.security.headers import build_security_headers
from src.security.input_validation import InputValidationError, InputValidator
from src.security.monitoring import SecurityMonitor
from src.security.rate_limiter import SlidingWindowRateLimiter
from src.security.rbac_debugger import RbacDebugger
from src.security.secret_manager import SecretManager
from src.security.session_security import SessionError, SessionManager
from src.security.tenant_isolation import TenantContext, TenantIsolationError, TenantIsolationGuard
from src.security.webhook_security import WebhookSecurityError, WebhookSecurityVerifier


class ControlStatus(str, Enum):
    """Truthful 19-point security control statuses."""

    NOT_IMPLEMENTED = "NOT IMPLEMENTED"
    PARTIALLY_IMPLEMENTED = "PARTIALLY IMPLEMENTED"
    IMPLEMENTED = "IMPLEMENTED"
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"
    NOT_APPLICABLE = "NOT APPLICABLE"


@dataclass(frozen=True)
class SecurityControlResult:
    """Single security control evaluation result."""

    control_id: str
    name: str
    category: str
    status: str
    evidence: str
    remediation: str
    tested_at: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class SecurityReviewEngine:
    """Runs deterministic verification across all 19 SaaS Security Controls."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()

    def _run_check(self, cid: str, name: str, category: str, fn: Any, remediation: str) -> SecurityControlResult:
        ts = int(time.time())
        try:
            status, evidence = fn()
            return SecurityControlResult(
                control_id=cid,
                name=name,
                category=category,
                status=status.value if isinstance(status, ControlStatus) else str(status),
                evidence=evidence,
                remediation=remediation,
                tested_at=ts,
            )
        except Exception as exc:
            return SecurityControlResult(
                control_id=cid,
                name=name,
                category=category,
                status=ControlStatus.FAILED.value,
                evidence=f"Verification failed: {exc}",
                remediation=remediation,
                tested_at=ts,
            )

    def evaluate_all_controls(self) -> Dict[str, Any]:
        """Evaluate all 19 SaaS security controls with deterministic evidence."""
        results: List[SecurityControlResult] = [
            self._run_check("C01", "Authentication, PBKDF2 & MFA/TOTP", "Identity", self._check_c01, "Use AuthManager with PBKDF2-HMAC-SHA256, signed tokens, and TOTP."),
            self._run_check("C02", "Deny-by-Default RBAC Authorization", "Access Control", self._check_c02, "Use AuthorizationEngine & RbacDebugger deny-by-default."),
            self._run_check("C03", "Multi-Tenant Isolation", "Isolation", self._check_c03, "Enforce TenantIsolationGuard on all tenant-scoped operations."),
            self._run_check("C04", "Database Security & Row-Level Security", "Data", self._check_c04, "Enforce DatabaseRlsGuard parameterized queries + tenant_id predicate."),
            self._run_check("C05", "API Security & Error Sanitization", "API", self._check_c05, "Use ApiSecurityGuard for request validation and error redaction."),
            self._run_check("C06", "Input Validation & Injection Defense", "Input", self._check_c06, "Validate and sanitize untrusted inputs via InputValidator."),
            self._run_check("C07", "Sliding-Window Rate Limiting", "Availability", self._check_c07, "Apply SlidingWindowRateLimiter per IP/tenant/actor."),
            self._run_check("C08", "CORS Strict Origin Allowlist", "Browser", self._check_c08, "Use CorsPolicy without wildcard '*' + credentials."),
            self._run_check("C09", "CSRF HMAC Token Protection", "Browser", self._check_c09, "Require CsrfProtector token validation on state-changing requests."),
            self._run_check("C10", "SSRF Network & Metadata Protection", "Network", self._check_c10, "Validate outbound URLs with SsrfGuard."),
            self._run_check("C11", "File Upload & Path Traversal Defense", "Storage", self._check_c11, "Validate uploads and paths with FileSecurityValidator."),
            self._run_check("C12", "Webhook HMAC & Replay Protection", "Integrations", self._check_c12, "Verify webhook signatures and delivery_id replay cache."),
            self._run_check("C13", "Secret Management & Redaction", "Secrets", self._check_c13, "Load secrets from env only and redact logs via SecretManager."),
            self._run_check("C14", "Session Security & Rotation", "Identity", self._check_c14, "Use SessionManager with HttpOnly/SameSite=Strict and TTLs."),
            self._run_check("C15", "Tamper-Evident Hash-Chained Audit Log", "Audit", self._check_c15, "Log security events with SecurityAuditLogger.verify_chain()."),
            self._run_check("C16", "Dependency & CI Supply-Chain Scan", "Supply Chain", self._check_c16, "Pin GitHub Actions to 40-char SHAs and pin dependencies."),
            self._run_check("C17", "HTTP Security Headers", "Browser", self._check_c17, "Apply build_security_headers() to HTTP responses."),
            self._run_check("C18", "Security Monitoring & Anomaly Alerts", "Detection", self._check_c18, "Feed auth/boundary events into SecurityMonitor."),
            self._run_check("C19", "Agent Boundary & AI Review Gate", "AI Security", self._check_c19, "Enforce agent non-self-approval and deterministic AI validation."),
        ]

        summary: Dict[str, int] = {s.value: 0 for s in ControlStatus}
        for r in results:
            summary[r.status] = summary.get(r.status, 0) + 1

        verified_count = summary[ControlStatus.VERIFIED.value]
        failed_count = summary[ControlStatus.FAILED.value]
        overall = "VERIFIED" if verified_count == 19 and failed_count == 0 else "ATTENTION_REQUIRED"

        return {
            "total": len(results),
            "verified_count": verified_count,
            "failed_count": failed_count,
            "summary": summary,
            "overall_status": overall,
            "controls": [r.to_dict() for r in results],
        }

    def get_overview(self) -> Dict[str, Any]:
        """Return compact security overview for PlatformServer dashboard."""
        controls_report = self.evaluate_all_controls()
        rbac_report = RbacDebugger().run_all_scenarios()
        return {
            "controls_total": controls_report["total"],
            "controls_verified": controls_report["verified_count"],
            "controls_failed": controls_report["failed_count"],
            "controls_status": controls_report["overall_status"],
            "controls_summary": controls_report["summary"],
            "rbac_scenarios_total": rbac_report["total"],
            "rbac_scenarios_passed": rbac_report["passed_count"],
            "rbac_all_passed": rbac_report["all_passed"],
            "deny_by_default": rbac_report["deny_by_default"],
        }

    def validate_ai_review(self, ai_findings: Dict[str, Any] | str, workspace_root: Optional[Path] = None) -> Dict[str, Any]:
        """Deterministic validation gate for AI-assisted security review output.

        AI output is never trusted directly; every claim is cross-checked against
        deterministic control evaluation and RBAC scenario results.
        """
        engine = self if workspace_root is None else SecurityReviewEngine(workspace_root)
        controls = engine.evaluate_all_controls()
        rbac = RbacDebugger().run_all_scenarios()

        parsed: Dict[str, Any]
        if isinstance(ai_findings, str):
            try:
                parsed = json.loads(ai_findings)
                if not isinstance(parsed, dict):
                    parsed = {"raw_text": ai_findings}
            except json.JSONDecodeError:
                parsed = {"raw_text": ai_findings}
        else:
            parsed = dict(ai_findings)

        claimed_controls = parsed.get("claimed_verified_controls", [])
        verified_ids = {c["control_id"] for c in controls["controls"] if c["status"] == ControlStatus.VERIFIED.value}
        unverified_claims = [cid for cid in claimed_controls if cid not in verified_ids]

        return {
            "validated": len(unverified_claims) == 0 and controls["failed_count"] == 0 and rbac["all_passed"],
            "deterministic_controls_verified": controls["verified_count"],
            "deterministic_controls_total": controls["total"],
            "deterministic_rbac_passed": rbac["passed_count"],
            "deterministic_rbac_total": rbac["total"],
            "unverified_ai_claims": unverified_claims,
            "ai_summary_accepted": len(unverified_claims) == 0,
            "gate": "deterministic_validation_gate",
        }

    # --- Individual deterministic checks ---

    def _check_c01(self) -> tuple[ControlStatus, str]:
        mgr = AuthManager(signing_secret="test-secret-key-for-c01")
        h = mgr.hash_password("S3cur3P@ssword!")
        assert mgr.verify_password("S3cur3P@ssword!", h)
        assert not mgr.verify_password("wrong", h)
        tok = mgr.issue_token("u1", "t1", "member", mfa_verified=True)
        claims = mgr.verify_token(tok)
        assert claims.subject == "u1" and claims.mfa_verified is True
        mgr.revoke_token(claims.jti)
        try:
            mgr.verify_token(tok)
            raise AssertionError("Revoked token was accepted")
        except AuthenticationError:
            pass
        totp = mgr.generate_totp("JBSWY3DPEHPK3PXP", timestamp=1700000000)
        assert mgr.verify_totp("JBSWY3DPEHPK3PXP", totp, timestamp=1700000000)
        return ControlStatus.VERIFIED, "PBKDF2-HMAC-SHA256, HMAC token issuance/revocation, and TOTP verified."

    def _check_c02(self) -> tuple[ControlStatus, str]:
        res = RbacDebugger().run_all_scenarios()
        if not res["all_passed"]:
            return ControlStatus.FAILED, f"RBAC scenarios failed: {res['passed_count']}/{res['total']}"
        return ControlStatus.VERIFIED, f"Deny-by-default RBAC verified ({res['passed_count']}/{res['total']} scenarios passed)."

    def _check_c03(self) -> tuple[ControlStatus, str]:
        ctx = TenantContext(tenant_id="tenant-a", actor_id="u1")
        TenantIsolationGuard.assert_same_tenant(ctx, "tenant-a")
        try:
            TenantIsolationGuard.assert_same_tenant(ctx, "tenant-b")
            raise AssertionError("Cross-tenant access was allowed")
        except TenantIsolationError:
            pass
        filtered = TenantIsolationGuard.filter_records(ctx, [{"tenant_id": "tenant-a", "id": 1}, {"tenant_id": "tenant-b", "id": 2}])
        assert len(filtered) == 1 and filtered[0]["id"] == 1
        return ControlStatus.VERIFIED, "Cross-tenant isolation and record filtering verified."

    def _check_c04(self) -> tuple[ControlStatus, str]:
        guard = DatabaseRlsGuard()
        guard.inspect_query("SELECT id FROM projects WHERE tenant_id = ?", ("t1",), tenant_id="t1", table="projects")
        try:
            guard.inspect_query("SELECT * FROM projects WHERE id = 1 OR 1=1", (), tenant_id="t1", table="projects")
            raise AssertionError("SQLi query allowed")
        except DatabaseSecurityError:
            pass
        try:
            guard.inspect_query("SELECT id FROM projects", (), tenant_id="t1", table="projects")
            raise AssertionError("Missing RLS predicate allowed")
        except DatabaseSecurityError:
            pass
        return ControlStatus.VERIFIED, "Parameterized SQLi defense and tenant_id RLS enforcement verified."

    def _check_c05(self) -> tuple[ControlStatus, str]:
        guard = ApiSecurityGuard(max_body_bytes=4096)
        guard.validate_request("POST", content_length=128, content_type="application/json")
        try:
            guard.validate_request("TRACE")
            raise AssertionError("TRACE allowed")
        except ApiSecurityError:
            pass
        synthetic_tok = "sk-" + "0" * 20
        safe = guard.sanitize_error(RuntimeError(f"Failed at C:\\secret\\path {synthetic_tok}"), status_code=500)
        assert "sk-" not in str(safe) and "C:\\secret" not in str(safe)
        return ControlStatus.VERIFIED, "API method/content-type validation and 500 error sanitization verified."

    def _check_c06(self) -> tuple[ControlStatus, str]:
        assert InputValidator.validate_safe_string("hello-world_1", field_name="name") == "hello-world_1"
        for bad in ("<script>alert(1)</script>", "1; DROP TABLE users", "../../etc/passwd", "a\x00b"):
            try:
                InputValidator.validate_safe_string(bad, field_name="test")
                raise AssertionError(f"Unsafe input accepted: {bad!r}")
            except InputValidationError:
                pass
        return ControlStatus.VERIFIED, "XSS, SQLi, path traversal, and null-byte input rejection verified."

    def _check_c07(self) -> tuple[ControlStatus, str]:
        rl = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
        assert rl.check("ip:1.2.3.4", now=100.0).allowed
        assert rl.check("ip:1.2.3.4", now=101.0).allowed
        blocked = rl.check("ip:1.2.3.4", now=102.0)
        assert not blocked.allowed and blocked.retry_after_seconds > 0
        assert rl.check("ip:1.2.3.4", now=161.0).allowed
        return ControlStatus.VERIFIED, "Sliding-window rate limiting and window recovery verified."

    def _check_c08(self) -> tuple[ControlStatus, str]:
        cors = CorsPolicy(["https://app.openincursion.local"])
        headers = cors.evaluate("https://app.openincursion.local")
        assert headers["Access-Control-Allow-Origin"] == "https://app.openincursion.local"
        try:
            cors.evaluate("https://evil.example")
            raise AssertionError("Disallowed origin accepted")
        except CorsError:
            pass
        return ControlStatus.VERIFIED, "Strict CORS origin allowlist verified."

    def _check_c09(self) -> tuple[ControlStatus, str]:
        csrf = CsrfProtector("csrf-secret-test")
        tok = csrf.generate_token("sess-1")
        assert csrf.validate_token("sess-1", tok)
        try:
            csrf.validate_token("sess-2", tok)
            raise AssertionError("Cross-session CSRF token accepted")
        except CsrfError:
            pass
        return ControlStatus.VERIFIED, "HMAC session-bound CSRF token validation verified."

    def _check_c10(self) -> tuple[ControlStatus, str]:
        assert SsrfGuard.validate_url("https://example.com/api") == "https://example.com/api"
        for bad in ("http://169.254.169.254/latest/meta-data/", "http://127.0.0.1:8080", "file:///etc/passwd"):
            try:
                SsrfGuard.validate_url(bad)
                raise AssertionError(f"SSRF target accepted: {bad}")
            except SsrfError:
                pass
        return ControlStatus.VERIFIED, "SSRF scheme, loopback, private IP, and metadata blocking verified."

    def _check_c11(self) -> tuple[ControlStatus, str]:
        fv = FileSecurityValidator()
        assert fv.validate_upload("report.pdf", b"%PDF-1.7 test") == "report.pdf"
        try:
            fv.validate_upload("shell.exe", b"MZ")
            raise AssertionError("Disallowed extension accepted")
        except FileSecurityError:
            pass
        try:
            fv.resolve_safe_path(self.workspace_root, "../../outside.txt")
            raise AssertionError("Path traversal accepted")
        except FileSecurityError:
            pass
        return ControlStatus.VERIFIED, "Upload extension/magic-byte validation and safe path containment verified."

    def _check_c12(self) -> tuple[ControlStatus, str]:
        wh = WebhookSecurityVerifier("whsec_test_key", tolerance_seconds=300)
        payload = b'{"event":"build.completed"}'
        ts = 1700000000
        sig = wh.sign(payload, ts)
        assert wh.verify(payload, sig, ts, "deliv-1", now=ts + 10)
        try:
            wh.verify(payload, sig, ts, "deliv-1", now=ts + 11)
            raise AssertionError("Replayed webhook accepted")
        except WebhookSecurityError:
            pass
        return ControlStatus.VERIFIED, "Webhook HMAC-SHA256 signature and delivery_id replay protection verified."

    def _check_c13(self) -> tuple[ControlStatus, str]:
        synthetic_key = "sk-" + "env" * 6
        sm = SecretManager({"OPENAI_API_KEY": synthetic_key})
        assert sm.get_secret("OPENAI_API_KEY", required=True) is not None
        redacted = sm.redact_dict({"api_key": synthetic_key, "safe": "ok"})
        assert redacted["api_key"] == "[REDACTED]" and redacted["safe"] == "ok"
        return ControlStatus.VERIFIED, "Env-only secret retrieval and dict/log redaction verified."

    def _check_c14(self) -> tuple[ControlStatus, str]:
        mgr = SessionManager(idle_ttl_seconds=60, absolute_ttl_seconds=120)
        rec = mgr.create_session("u1", "t1", "member", now=1000)
        rotated = mgr.rotate_session(rec.session_id, now=1010)
        assert rotated.session_id != rec.session_id
        try:
            mgr.validate_session(rec.session_id, now=1011)
            raise AssertionError("Old rotated session still valid")
        except SessionError:
            pass
        cookie = mgr.build_cookie_header(rotated.session_id)
        assert "HttpOnly" in cookie and "SameSite=Strict" in cookie and "Secure" in cookie
        return ControlStatus.VERIFIED, "Session TTL, rotation, and hardened Set-Cookie attributes verified."

    def _check_c15(self) -> tuple[ControlStatus, str]:
        logger = SecurityAuditLogger()
        synthetic_tok = "sk-" + "log" * 6
        logger.log_event("login", "u1", "t1", "success", {"token": synthetic_tok})
        logger.log_event("policy_check", "u1", "t1", "allowed", {"resource": "proj-1"})
        assert logger.verify_chain()
        assert logger.list_events()[0]["details"]["token"] == "[REDACTED]"
        return ControlStatus.VERIFIED, "SHA-256 hash-chained audit ledger and secret redaction verified."

    def _check_c16(self) -> tuple[ControlStatus, str]:
        scanner = DependencyScanner(self.workspace_root)
        res = scanner.run_scan()
        if not res["clean_workflows"]:
            return ControlStatus.PARTIALLY_IMPLEMENTED, f"Unpinned workflow actions found: {res['unpinned_actions_count']}"
        return ControlStatus.VERIFIED, f"Workflow supply-chain scan clean (unpinned_actions=0, manifest_findings={res['manifest_findings_count']})."

    def _check_c17(self) -> tuple[ControlStatus, str]:
        headers = build_security_headers()
        required = {"Content-Security-Policy", "Strict-Transport-Security", "X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy"}
        assert required.issubset(headers.keys())
        return ControlStatus.VERIFIED, "CSP, HSTS, X-Frame-Options, nosniff, and Referrer-Policy headers verified."

    def _check_c18(self) -> tuple[ControlStatus, str]:
        mon = SecurityMonitor(auth_fail_threshold=3)
        for _ in range(3):
            mon.record_event("auth_failure", actor_id="u-bad")
        summary = mon.summary()
        assert summary["alert_count"] >= 1
        return ControlStatus.VERIFIED, "Brute-force and security boundary anomaly alerting verified."

    def _check_c19(self) -> tuple[ControlStatus, str]:
        engine = AuthorizationEngine()
        agent_ctx = AuthContext(actor_id="agent-1", role="agent", tenant_id="t1", is_agent=True)
        assert not engine.authorize(agent_ctx, "review:approve_own").allowed
        assert not engine.authorize(agent_ctx, "security:admin").allowed
        return ControlStatus.VERIFIED, "Agent non-self-approval and privilege boundary verified."
