"""Comprehensive tests for 19 SaaS Security Controls, RBAC Debugger,
15-Component Debugger, AI Security Review Gate, and PlatformServer endpoints.
"""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from src.debugger import (
    AgentDebugger,
    ApiDebugger,
    CodeDebugger,
    DatabaseDebugger,
    DependencyDebugger,
    IntegrationDebugger,
    MasterDebugger,
    McpDebugger,
    PerformanceDebugger,
    RegressionVerificationEngine,
    RootCauseAnalyzer,
    RuntimeDebugger,
    SecurityDebugger,
    TestExecutionResult as RegressionTestResult,
    UiDebugger,
    WorkflowDebugger,
)
from src.open_incursion.engine.master import MasterEngine
from src.open_incursion.platform.server import create_server
from src.security import (
    ROLE_PERMISSION_MATRIX,
    AccessRequest,
    ControlStatus,
    CorsError,
    CorsPolicy,
    CsrfError,
    CsrfProtector,
    DatabaseRlsGuard,
    DatabaseSecurityError,
    DependencyScanner,
    FileSecurityError,
    FileSecurityValidator,
    InputValidationError,
    InputValidator,
    RateLimitExceededError,
    RbacDebugger,
    SecurityReviewEngine,
    SlidingWindowRateLimiter,
    SsrfError,
    SsrfGuard,
    WebhookSecurityError,
    WebhookSecurityVerifier,
    build_security_headers,
)

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def test_all_19_saas_security_controls(tmp_path: Path):
    engine = SecurityReviewEngine(WORKSPACE_ROOT)
    report = engine.evaluate_all_controls()

    assert report["total"] == 19
    assert len(report["controls"]) == 19
    valid_statuses = {s.value for s in ControlStatus}
    expected_ids = {f"C{i:02d}" for i in range(1, 20)}
    actual_ids = {c["control_id"] for c in report["controls"]}
    assert actual_ids == expected_ids

    for ctrl in report["controls"]:
        assert ctrl["status"] in valid_statuses
        assert ctrl["evidence"]
        assert ctrl["remediation"]

    assert report["failed_count"] == 0
    assert report["verified_count"] >= 18

    overview = engine.get_overview()
    assert overview["controls_total"] == 19
    assert overview["controls_verified"] == report["verified_count"]
    assert overview["rbac_all_passed"] is True
    assert overview["deny_by_default"] is True

    # On a clean workspace with SHA-pinned workflows, all 19 controls verify 19/19
    wf_dir = tmp_path / ".github" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / "ci.yml").write_text(
        "steps:\n  - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262\n",
        encoding="utf-8",
    )
    clean_report = SecurityReviewEngine(tmp_path).evaluate_all_controls()
    assert clean_report["verified_count"] == 19
    assert clean_report["overall_status"] == "VERIFIED"


def test_rate_limiter_sliding_window():
    limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=10)
    assert limiter.check("tenant-1:ip-1", now=100.0).allowed is True
    assert limiter.check("tenant-1:ip-1", now=101.0).allowed is True
    res3 = limiter.check("tenant-1:ip-1", now=102.0)
    assert res3.allowed is True
    assert res3.remaining == 0

    blocked = limiter.check("tenant-1:ip-1", now=103.0)
    assert blocked.allowed is False
    assert blocked.retry_after_seconds >= 1

    with pytest.raises(RateLimitExceededError):
        limiter.require("tenant-1:ip-1", now=104.0)

    # Window slides after 10 seconds past the first request (t=100.0)
    recovered = limiter.check("tenant-1:ip-1", now=110.5)
    assert recovered.allowed is True


def test_cors_csrf_and_ssrf_protections():
    with pytest.raises(ValueError):
        CorsPolicy(["*"], allow_credentials=True)

    cors = CorsPolicy(["http://127.0.0.1:8787"], allow_credentials=True)
    headers = cors.evaluate("http://127.0.0.1:8787/")
    assert headers["Access-Control-Allow-Origin"] == "http://127.0.0.1:8787"
    assert headers["Access-Control-Allow-Credentials"] == "true"
    with pytest.raises(CorsError):
        cors.evaluate("https://evil.example.com")

    csrf = CsrfProtector(secret="unit-test-csrf-secret")
    token = csrf.generate_token("sess-123")
    assert csrf.validate_token("sess-123", token) is True
    with pytest.raises(CsrfError):
        csrf.validate_token("sess-999", token)
    with pytest.raises(CsrfError):
        csrf.validate_token("sess-123", "tampered.token")

    assert SsrfGuard.validate_url("https://api.github.com/repos") == "https://api.github.com/repos"
    for bad_url in (
        "http://127.0.0.1:8080/admin",
        "http://localhost:8787/internal",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "file:///etc/passwd",
    ):
        with pytest.raises(SsrfError):
            SsrfGuard.validate_url(bad_url)


def test_sqli_and_input_sanitization():
    assert InputValidator.sanitize_text("hello <b>world</b>", escape_html=True) == "hello &lt;b&gt;world&lt;/b&gt;"
    with pytest.raises(InputValidationError):
        InputValidator.sanitize_text("bad\x00input")

    assert InputValidator.validate_safe_string("project-alpha_01", field_name="name") == "project-alpha_01"
    for payload in (
        "<script>alert(1)</script>",
        "admin' OR 1=1 --",
        "1 UNION SELECT username, password FROM users",
        "../../etc/passwd",
        "$(rm -rf /)",
    ):
        with pytest.raises(InputValidationError):
            InputValidator.validate_safe_string(payload, field_name="untrusted")

    rls = DatabaseRlsGuard()
    rls.inspect_query("SELECT id FROM projects WHERE tenant_id = ?", ("t1",), tenant_id="t1", table="projects")
    with pytest.raises(DatabaseSecurityError):
        rls.inspect_query("SELECT * FROM projects WHERE id = 1 OR 1=1", (), tenant_id="t1", table="projects")
    with pytest.raises(DatabaseSecurityError):
        rls.inspect_query("SELECT id FROM projects", (), tenant_id="t1", table="projects")


def test_file_upload_validation_and_path_containment(tmp_path: Path):
    fv = FileSecurityValidator(max_bytes=1024)
    assert fv.validate_upload("report.pdf", b"%PDF-1.7 valid") == "report.pdf"
    assert fv.validate_upload("diagram.png", b"\x89PNG\r\n\x1a\ncontent") == "diagram.png"

    with pytest.raises(FileSecurityError):
        fv.validate_upload("payload.exe", b"MZ")
    with pytest.raises(FileSecurityError):
        fv.validate_upload("spoofed.png", b"NOT_A_PNG_HEADER")
    with pytest.raises(FileSecurityError):
        fv.validate_upload("large.txt", b"a" * 2048)

    safe_path = fv.resolve_safe_path(tmp_path, "subdir/notes.txt")
    assert str(safe_path).startswith(str(tmp_path.resolve()))
    with pytest.raises(FileSecurityError):
        fv.resolve_safe_path(tmp_path, "../../outside.txt")


def test_webhook_hmac_and_replay_protection():
    verifier = WebhookSecurityVerifier("whsec_unit_test_key", tolerance_seconds=300)
    payload = b'{"event":"deployment.succeeded"}'
    ts = 1700000000
    sig = verifier.sign(payload, ts)

    assert verifier.verify(payload, sig, ts, "delivery-001", now=ts + 15) is True

    with pytest.raises(WebhookSecurityError):
        verifier.verify(payload, sig, ts, "delivery-001", now=ts + 20)
    with pytest.raises(WebhookSecurityError):
        verifier.verify(payload, "sha256=" + "0" * 64, ts, "delivery-002", now=ts + 20)
    with pytest.raises(WebhookSecurityError):
        verifier.verify(payload, sig, ts, "delivery-003", now=ts + 1000)


def test_security_headers_and_dependency_scanner(tmp_path: Path):
    headers = build_security_headers()
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "max-age=" in headers["Strict-Transport-Security"]
    assert headers["Cache-Control"] == "no-store"

    repo_scan = DependencyScanner(WORKSPACE_ROOT).run_scan()
    assert isinstance(repo_scan["unpinned_actions_count"], int)
    assert isinstance(repo_scan["manifest_findings_count"], int)

    wf_dir = tmp_path / ".github" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / "ci.yml").write_text("steps:\n  - uses: actions/checkout@v4\n", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("pytest>=7.0\n", encoding="utf-8")
    dirty_scan = DependencyScanner(tmp_path).run_scan()
    assert dirty_scan["clean_workflows"] is False
    assert dirty_scan["unpinned_actions_count"] == 1
    assert dirty_scan["manifest_findings_count"] == 1

    (wf_dir / "ci.yml").write_text(
        "steps:\n  - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262\n",
        encoding="utf-8",
    )
    (tmp_path / "requirements.txt").write_text("pytest==9.1.1\n", encoding="utf-8")
    clean_scan = DependencyScanner(tmp_path).run_scan()
    assert clean_scan["clean_workflows"] is True
    assert clean_scan["unpinned_actions_count"] == 0
    assert clean_scan["manifest_findings_count"] == 0


def test_rbac_debugger_deny_by_default_and_12_scenarios():
    dbg = RbacDebugger()
    matrix = dbg.get_matrix()
    assert "viewer" in matrix and "admin" in matrix and "agent" in matrix
    assert matrix == {k: sorted(v) for k, v in ROLE_PERMISSION_MATRIX.items()}

    # Deny-by-default on missing actor/unknown action
    anon = dbg.check_access(AccessRequest("", "viewer", "t1", "project:read"))
    assert anon.allowed is False and anon.deny_by_default is True

    unknown_action = dbg.check_access(AccessRequest("u1", "admin", "t1", "nuclear:launch"))
    assert unknown_action.allowed is False

    # All 12 privilege-escalation / IDOR / cross-tenant / agent-bypass scenarios
    report = dbg.run_all_scenarios()
    assert report["total"] == 12
    assert report["passed_count"] == 12
    assert report["all_passed"] is True
    assert len(report["scenarios"]) == 12
    assert all(s["passed"] is True for s in report["scenarios"])


def test_all_15_debugger_components_root_cause_and_regression(tmp_path: Path):
    master = MasterDebugger(tmp_path)
    overview = master.get_overview()
    assert overview["total_components"] == 15
    assert len(overview["specialized_debuggers"]) == 12
    assert len(overview["core_engines"]) == 3

    # Verify all 12 specialized debuggers detect problems & produce safe reproduction
    samples = [
        (CodeDebugger(), {"code": "def f(x=[]):\n    try:\n        return eval('1')\n    except:\n        pass\n"}),
        (RuntimeDebugger(), {"traceback": "Traceback (most recent call last):\nValueError: bad value"}),
        (ApiDebugger(), {"status_code": 500, "url": "https://api.example.com/v1/items", "headers": {}}),
        (DatabaseDebugger(), {"sql": "DELETE FROM users"}),
        (IntegrationDebugger(), {"service": "stripe", "endpoint": "http://api.stripe.com/v1/charges"}),
        (McpDebugger(), {"jsonrpc": "1.0", "method": "tools/call", "transport": "http://0.0.0.0:9000"}),
        (AgentDebugger(), {"agent_id": "a1", "steps": 50, "max_steps": 10, "action": "review:approve_own"}),
        (WorkflowDebugger(), {"steps": [{"id": "a", "depends_on": ["b"]}, {"id": "b", "depends_on": ["a"]}]}),
        (SecurityDebugger(), {"code": "api_key = 'sk-1234567890abcdef1234567890'\n"}),
        (PerformanceDebugger(), {"latency_ms": 2500, "memory_mb": 1024}),
        (DependencyDebugger(), {"requirements": "pytest>=7.0\n", "modules": ["nonexistent_pkg_xyz_123"]}),
        (UiDebugger(), {"html": "<img src='a.png'><input type='text'>"}),
    ]
    for dbg, target in samples:
        res = dbg.diagnose(target)
        assert res.status in {"ISSUE_DETECTED", "CRITICAL"}
        assert len(res.problems_detected) >= 1
        assert res.reproduction.get("safe") is True
        assert len(res.recommendations) >= 1

    # MasterDebugger end-to-end diagnose + RootCauseAnalyzer
    diag = master.diagnose(
        target={"code": "def bad(x=[]):\n    return eval('1')\n"},
        problem_description="Static code and security defect in module",
        domains=["code", "security"],
    )
    assert diag["status"] in {"ISSUE_DETECTED", "CRITICAL"}
    assert diag["problems_count"] >= 1
    assert diag["root_cause_report"]["root_cause"]
    assert diag["impact_explanation"]
    assert len(diag["fix_recommendations"]) >= 1

    # Controlled PatchProposal approval gate for destructive/production changes
    target_file = tmp_path / "app.py"
    target_file.write_text("x = eval('1')\n", encoding="utf-8")
    prop = master.propose_patch(
        target_file="app.py",
        original="x = eval('1')\n",
        updated="x = 1\n",
        description="Replace eval with literal",
        destructive=True,
        environment="production",
        risk_level="high",
    )
    assert prop.requires_approval is True
    assert prop.approved is False

    blocked_apply = master.apply_patch(prop.proposal_id, dry_run=False)
    assert blocked_apply["applied"] is False

    approved = master.approve_patch(prop.proposal_id, approver="lead-reviewer")
    assert approved["approved"] is True
    applied = master.apply_patch(prop.proposal_id, updated_content="x = 1\n", dry_run=False)
    assert applied["applied"] is True

    # RegressionVerificationEngine: NOT_RUN without test_result, VERIFIED with passing tests
    rca = RootCauseAnalyzer()
    assert rca.analyze("", []).category == "unknown"

    reg = RegressionVerificationEngine()
    not_run = reg.verify_fix(incident_id=diag["root_cause_report"]["incident_id"])
    assert not_run.status == "NOT_RUN"

    verified = master.verify_regression(
        incident_id=diag["root_cause_report"]["incident_id"],
        pre_fix_problems=diag["problems_detected"],
        post_fix_diagnostic={"problems_detected": []},
        test_result=RegressionTestResult(
            command=["pytest", "-q"],
            passed=True,
            return_code=0,
            total_tests=5,
            passed_tests=5,
        ),
    )
    assert verified.status == "VERIFIED"
    assert verified.approval_gates_respected is True


def test_ai_security_review_deterministic_validation_gate():
    sec = SecurityReviewEngine(WORKSPACE_ROOT)
    rejected = sec.validate_ai_review({"claimed_verified_controls": ["C99"]})
    assert rejected["validated"] is False
    assert rejected["ai_summary_accepted"] is False
    assert "C99" in rejected["unverified_ai_claims"]

    master = MasterEngine()
    ai_res = master.ai_security_review(target="workspace")
    assert ai_res["ai_certifies_security"] is False
    assert ai_res["validation"]["gate"] == "deterministic_validation_gate"
    assert ai_res["validation"]["validated"] is True


def test_platform_server_security_and_debugger_endpoints():
    server = create_server(host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"

    try:
        with urllib.request.urlopen(f"{base}/") as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "Security" in html
            assert "Debugger" in html

        for ep in (
            "/api/v1/security/overview",
            "/api/v1/security/controls",
            "/api/v1/security/rbac",
            "/api/v1/debugger/overview",
            "/api/v1/debugger/sessions",
        ):
            with urllib.request.urlopen(f"{base}{ep}") as resp:
                assert resp.status == 200
                data = json.loads(resp.read().decode("utf-8"))
                assert isinstance(data, dict)

        diag_req = urllib.request.Request(
            f"{base}/api/v1/debugger/diagnose",
            data=json.dumps({
                "target": {"code": "def f(x=[]):\n    return x\n"},
                "problem_description": "Mutable default check",
                "domains": ["code"],
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(diag_req) as resp:
            assert resp.status == 200
            diag_out = json.loads(resp.read().decode("utf-8"))
            assert diag_out["problems_count"] >= 1
            assert "root_cause_report" in diag_out

        ai_req = urllib.request.Request(
            f"{base}/api/v1/security/ai-review",
            data=json.dumps({"target": "platform", "provider": "openai"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(ai_req) as resp:
            assert resp.status == 200
            ai_out = json.loads(resp.read().decode("utf-8"))
            assert ai_out["ai_certifies_security"] is False
            assert ai_out["validation"]["validated"] is True
    finally:
        server.shutdown()
        server.server_close()
