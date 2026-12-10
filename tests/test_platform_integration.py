"""Comprehensive integration tests for the Open Incursion platform."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from src.open_incursion.config.urls import NAMED_UI_ROUTES, UrlConfig
from src.open_incursion.engine.master import MasterOrchestrator
from src.open_incursion.mcp.core_server import OpenIncursionCoreMcpServer
from src.open_incursion.mcp.server_registry import McpConnectionStatus, McpServerRegistry, McpTransport
from src.open_incursion.memory.engine import (
    ApprovalState,
    EvidenceClassification,
    MemoryCategory,
    MemoryEngine,
    SecretRejectedError,
)
from src.open_incursion.planning.engine import (
    AiIdeHandoffPackager,
    PlanningBoundaryError,
    PlanningEngine,
    PlanningMode,
)
from src.open_incursion.platform.server import PLATFORM_SECTIONS, create_server
from src.open_incursion.providers.router import AiProviderRouter, RoutingRequest
from src.open_incursion.review.independent import (
    IndependentReviewEngine,
    ReviewIsolationError,
    ReviewLifecycleState,
)
from src.open_incursion.security.policy import AuditLogger, CredentialManager


def _http_json(url: str, *, method: str = "GET", payload: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def test_url_config_routes_and_security() -> None:
    dev_cfg = UrlConfig(environment="dev")
    prod_cfg = UrlConfig(environment="prod")

    assert dev_cfg.base_url == "http://127.0.0.1:8787"
    assert prod_cfg.base_url == "https://platform.open-incursion.local"
    assert len(NAMED_UI_ROUTES) == 14
    assert dev_cfg.list_routes() == NAMED_UI_ROUTES
    assert dev_cfg.route_url("mcp") == "http://127.0.0.1:8787/mcp"

    assert dev_cfg.validate_redirect("/projects?id=1") == "/projects?id=1"
    assert dev_cfg.validate_redirect("http://127.0.0.1:8787/memory") == "http://127.0.0.1:8787/memory"

    with pytest.raises(ValueError):
        dev_cfg.validate_redirect("https://evil.example.com/phish")

    with pytest.raises(ValueError):
        dev_cfg.validate_redirect("//evil.example.com/phish")

    with pytest.raises(ValueError):
        dev_cfg.build_url("/api/v1/overview", query={"api_key": "secret-value"})

    with pytest.raises(ValueError):
        UrlConfig.reject_credentials_in_query("/?token=abc123")


def test_credential_manager_env_only_and_redaction(monkeypatch: pytest.MonkeyPatch) -> None:
    secret_val = "sk-test-1234567890abcdef"
    monkeypatch.setenv("OPEN_INCURSION_TEST_KEY", secret_val)

    cm = CredentialManager()
    rec = cm.register_credential(provider_id="openai", env_var="OPEN_INCURSION_TEST_KEY")
    assert rec.secret_reference == "env://OPEN_INCURSION_TEST_KEY"
    assert cm.has_credential("openai") is True
    assert secret_val not in json.dumps(cm.list_records())

    logger = AuditLogger(credential_manager=cm)
    event = logger.log(
        actor="tester",
        project_id="proj-sec",
        operation="provider_check",
        decision="ALLOW",
        status="OK",
        details={"api_key": secret_val, "note": f"Bearer {secret_val}"},
    )
    serialized = json.dumps(event.to_dict())
    assert secret_val not in serialized
    assert "[REDACTED]" in serialized


def test_mcp_server_registry_truthful_statuses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISSING_MCP_TOKEN", raising=False)
    monkeypatch.setenv("PRESENT_MCP_TOKEN", "valid-env-token")

    registry = McpServerRegistry()
    unconfigured = registry.register_server(
        server_id="srv_unconf",
        display_name="Unconfigured Server",
        provider_id="custom",
        transport=McpTransport.STREAMABLE_HTTP,
        endpoint="",
    )
    assert unconfigured.status == McpConnectionStatus.NOT_CONFIGURED

    auth_needed = registry.register_server(
        server_id="srv_auth",
        display_name="Auth Needed Server",
        provider_id="github",
        transport=McpTransport.STREAMABLE_HTTP,
        endpoint="https://api.githubcopilot.com/mcp",
        auth_env_var="MISSING_MCP_TOKEN",
    )
    assert auth_needed.status == McpConnectionStatus.AUTHENTICATION_REQUIRED

    configured = registry.register_server(
        server_id="srv_conf",
        display_name="Configured Server",
        provider_id="linear",
        transport=McpTransport.STREAMABLE_HTTP,
        endpoint="https://mcp.linear.app/sse",
        auth_env_var="PRESENT_MCP_TOKEN",
    )
    assert configured.status == McpConnectionStatus.CONFIGURED


def test_core_mcp_server_read_only_resources_and_tools() -> None:
    server = OpenIncursionCoreMcpServer()
    tools = {t["name"] for t in server.list_tools()}
    assert {
        "project_get_summary",
        "planning_list_stages",
        "requirements_search",
        "artifacts_list",
        "connection_get_status",
    }.issubset(tools)

    resources = server.list_resources("default")
    assert len(resources) >= 4

    summary = server.call_tool("project_get_summary", {"project_id": "default"})
    assert summary["readOnly"] is True
    assert summary["data"]["project_id"] == "default"
    stages = server.call_tool("planning_list_stages", {"project_id": "default"})
    assert len(stages["data"]["stages"]) >= 1
    reqs = server.call_tool("requirements_search", {"project_id": "default", "query": "planning"})
    assert len(reqs["data"]["requirements"]) >= 1
    artifacts = server.call_tool("artifacts_list", {"project_id": "default"})
    assert len(artifacts["data"]["artifacts"]) >= 1


def test_memory_engine_authority_search_conflicts_and_secret_rejection() -> None:
    engine = MemoryEngine()

    with pytest.raises(SecretRejectedError):
        engine.create_record(
            project_id="proj-1",
            category=MemoryCategory.SECURITY_RISK,
            title="Leaked key",
            content="sk-1234567890abcdef1234567890",
        )

    rec1 = engine.create_record(
        project_id="proj-1",
        category=MemoryCategory.ARCHITECTURE_DECISIONS,
        title="Database Choice",
        content="Use PostgreSQL for transactional integrity.",
        topic_key="db-choice",
        evidence_type=EvidenceClassification.DIRECTLY_OBSERVED,
    )
    approved = engine.approve_record(rec1.record_id, approver="lead-architect")
    assert approved.approval_state == ApprovalState.APPROVED

    # Proposing an update creates v2 while preserving immutable v1
    v2 = engine.propose_update(rec1.record_id, content="Consider SQLite for local mode.", author="planner")
    assert v2.version == 2
    assert engine.get_record(rec1.record_id, version=1).approval_state == ApprovalState.APPROVED

    # Conflicting topic record triggers conflict detection
    engine.create_record(
        project_id="proj-1",
        category=MemoryCategory.ARCHITECTURE_DECISIONS,
        title="Alternative DB Choice",
        content="Use DynamoDB instead of relational storage.",
        topic_key="db-choice",
    )
    conflicts = engine.detect_conflicts("proj-1")
    assert len(conflicts) >= 1

    results = engine.search("SQLite", project_id="proj-1")
    assert any(r.record_id == rec1.record_id for r in results)


def test_planning_engine_modes_boundary_and_handoff(tmp_path: Path) -> None:
    (tmp_path / "README.md").write_text("# Sample Target\n", encoding="utf-8")
    (tmp_path / "app.py").write_text("print('hello')\n", encoding="utf-8")

    engine = PlanningEngine()

    with pytest.raises(PlanningBoundaryError):
        engine.assert_planning_only("write_target_file")

    with pytest.raises(PlanningBoundaryError):
        engine.execute(
            project_id="proj-ro",
            mode=PlanningMode.EXISTING_PROJECT,
            title="Should Fail",
            target_path=str(tmp_path),
            read_only=False,
        )

    for mode in (
        PlanningMode.NEW_PROJECT,
        PlanningMode.EXISTING_PROJECT,
        PlanningMode.IMPLEMENTATION_PLANNING,
    ):
        plan = engine.execute(
            project_id=f"proj-{mode.value}",
            mode=mode,
            title=f"Plan {mode.value}",
            description="Verify 16-section structure",
            target_path=str(tmp_path) if mode == PlanningMode.EXISTING_PROJECT else None,
            requirements=["REQ-A: Enforce read-only boundary"],
        )
        assert plan.section_count == 16
        assert plan.read_only_enforced is True

    # Target files remain untouched
    assert (tmp_path / "app.py").read_text(encoding="utf-8") == "print('hello')\n"

    packager = AiIdeHandoffPackager()
    pkg = packager.build_package(plan, target_ide="cursor")
    validation = packager.validate_package(pkg)
    assert validation["valid"] is True
    assert pkg.is_approved_baseline is False
    assert pkg.status != "APPROVED"


def test_independent_review_engine_isolation_and_no_self_approval() -> None:
    review_engine = IndependentReviewEngine()

    # Must not simulate independence when fresh context is unavailable
    no_iso = review_engine.run_review(
        project_id="proj-rev",
        target_artifact_id="plan-1",
        target_version=1,
        draft_content={"title": "Plan", "drafter_conversation": "secret persuasion"},
        fresh_context_available=False,
    )
    assert no_iso.independent_review_performed is False
    assert no_iso.lifecycle_state == ReviewLifecycleState.NOT_PERFORMED_NO_ISOLATION

    # Isolated packet strips excluded drafter context keys
    report = review_engine.run_review(
        project_id="proj-rev",
        target_artifact_id="plan-1",
        target_version=1,
        draft_content={
            "title": "Plan",
            "sections": [],
            "drafter_conversation": "should be stripped",
            "private_reasoning": "should be stripped",
        },
        fresh_context_available=True,
    )
    assert report.independent_review_performed is True
    assert "drafter_conversation" not in report.packet.draft_content
    assert "private_reasoning" not in report.packet.draft_content
    assert len(report.findings) >= 1

    finding = report.findings[0]
    review_engine.propose_resolution(
        report.review_id,
        finding.finding_id,
        author_id="author-1",
        resolution_note="Added missing section details.",
    )
    with pytest.raises(ReviewIsolationError):
        review_engine.approve_resolution(
            report.review_id,
            finding.finding_id,
            approver_id="author-1",
            role="author",
        )


def test_ai_provider_router_separation_and_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    router = AiProviderRouter()
    snapshot = router.registry.snapshot()
    assert snapshot["host_vs_api"]["chatgpt_as_mcp_host"]["connection_type"] == "mcp_host"
    assert snapshot["host_vs_api"]["openai_api_direct"]["connection_type"] == "model_inference"

    decision_unconf = router.route(RoutingRequest(task_category="planning", allow_unconfigured_dry_run=False))
    assert decision_unconf.selected_provider_id is None

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-openai-key")
    decision_conf = router.route(RoutingRequest(task_category="planning"))
    assert decision_conf.selected_provider_id == "openai"
    assert decision_conf.selected_model_id is not None


def test_master_orchestrator_end_to_end() -> None:
    orch = MasterOrchestrator()
    plan_res = orch.execute_planning(
        project_id="orch-proj",
        mode="new_project",
        title="Orchestrator Test Project",
        description="End-to-end master orchestration check",
        requirements=["REQ-1: Browser-first UI"],
    )
    plan_id = plan_res["plan"]["plan_id"]
    assert plan_res["plan"]["section_count"] == 16

    review_res = orch.run_independent_review(
        project_id="orch-proj",
        artifact_id=plan_id,
        fresh_context_available=True,
    )
    assert review_res["independent_review_performed"] is True

    overview = orch.get_overview(project_id="orch-proj")
    assert overview["planning_only_boundary"] is True
    assert overview["plans_count"] >= 1
    core_info = orch.get_core_mcp_info()
    assert len(core_info["tools"]) >= 5


def test_live_http_server_ephemeral_port_end_to_end() -> None:
    server = create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[:2]
        base = f"http://{host}:{port}"

        # 1. Browser-first 14-section UI
        with urllib.request.urlopen(f"{base}/", timeout=5) as resp:
            assert resp.status == 200
            html_body = resp.read().decode("utf-8")
            assert len(PLATFORM_SECTIONS) == 14
            for sec in PLATFORM_SECTIONS:
                assert sec["label"] in html_body

        # 2. GET REST endpoints
        for ep in (
            "/api/v1/health",
            "/api/v1/overview",
            "/api/v1/mcp/servers",
            "/api/v1/mcp/core",
            "/api/v1/providers",
            "/api/v1/memory",
            "/api/v1/urls",
        ):
            status, payload = _http_json(f"{base}{ep}")
            assert status == 200
            assert isinstance(payload, dict)

        # 3. SSE endpoint (?once=1)
        with urllib.request.urlopen(f"{base}/api/v1/events?once=1", timeout=5) as resp:
            assert resp.status == 200
            assert "text/event-stream" in resp.headers.get("Content-Type", "")
            sse_text = resp.read().decode("utf-8")
            assert "event: connected" in sse_text

        # 4. POST /api/v1/planning/execute and /api/v1/review/run
        status, plan_resp = _http_json(
            f"{base}/api/v1/planning/execute",
            method="POST",
            payload={
                "project_id": "live-http-proj",
                "mode": "new_project",
                "title": "Live HTTP Test",
                "requirements": ["REQ-HTTP-1"],
            },
        )
        assert status == 200
        plan_id = plan_resp["plan"]["plan_id"]

        status, rev_resp = _http_json(
            f"{base}/api/v1/review/run",
            method="POST",
            payload={
                "project_id": "live-http-proj",
                "artifact_id": plan_id,
                "fresh_context_available": True,
            },
        )
        assert status == 200
        assert rev_resp["independent_review_performed"] is True

        # 5. Credential-in-query rejection
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(f"{base}/api/v1/health?token=leaked-secret", timeout=5)
        assert exc_info.value.code == 400
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
