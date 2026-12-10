"""Tests for Open Incursion 0.1.0 CLI, CommandRegistry, identity hygiene, and REST API."""

from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import threading
import tomllib
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import pytest

from src.open_incursion import __version__
from src.open_incursion.cli import (
    PLANNED_COMMANDS,
    CommandRegistry,
    CommandSpec,
)
from src.open_incursion.cli.main import create_registry, main
from src.open_incursion.platform.server import create_server

REPO_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_VERSION = "0.1.0"
EXPECTED_VERSION_BANNER = f"Open Incursion {EXPECTED_VERSION}"

IMPLEMENTED_SUBCOMMANDS = (
    "platform",
    "version",
    "status",
    "doctor",
    "agents",
    "skills",
    "workflows",
    "mcp",
    "security",
    "debug",
)

JSON_CAPABLE_SUBCOMMANDS = (
    "status",
    "doctor",
    "security",
    "debug",
    "mcp",
    "agents",
    "skills",
    "workflows",
)


def _http_json(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def _run_cli_capture(argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(argv)
    return code, buf.getvalue()


def test_authoritative_version_across_package_pyproject_and_cli() -> None:
    assert __version__ == EXPECTED_VERSION

    pyproject_data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject_data["project"]["name"] == "open-incursion"
    assert pyproject_data["project"]["version"] == EXPECTED_VERSION
    assert pyproject_data["project"]["scripts"]["open-incursion"] == "src.open_incursion.cli.main:main"

    proc = subprocess.run(
        [sys.executable, "-m", "src.open_incursion.cli.main", "--version"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stdout.strip() == EXPECTED_VERSION_BANNER

    code, out = _run_cli_capture(["version"])
    assert code == 0
    assert out.strip() == EXPECTED_VERSION_BANNER

    exe = shutil.which("open-incursion")
    if exe:
        exe_proc = subprocess.run([exe, "--version"], capture_output=True, text=True, check=False)
        assert exe_proc.returncode == 0
        assert exe_proc.stdout.strip() == EXPECTED_VERSION_BANNER


def test_cli_help_and_command_registry_structure() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "src.open_incursion.cli.main", "--help"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    for cmd in IMPLEMENTED_SUBCOMMANDS:
        assert cmd in proc.stdout

    registry = create_registry()
    implemented_names = {spec.name for spec in registry.implemented_commands()}
    planned_names = {spec.name for spec in registry.planned_commands()}

    assert set(IMPLEMENTED_SUBCOMMANDS).issubset(implemented_names)
    assert {name for name, _ in PLANNED_COMMANDS}.issubset(planned_names)
    assert all(spec.implemented for spec in registry.implemented_commands())
    assert all(not spec.implemented for spec in registry.planned_commands())

    # Extensibility: custom registration and alias lookup
    custom_registry = CommandRegistry()
    custom_registry.register(
        CommandSpec(
            name="custom-check",
            description="Custom check",
            handler=lambda _args: 0,
            aliases=("cc",),
        )
    )
    assert custom_registry.get("custom-check") is not None
    assert custom_registry.get("cc") is custom_registry.get("custom-check")
    assert isinstance(argparse.Namespace(), argparse.Namespace)


@pytest.mark.parametrize("subcommand", JSON_CAPABLE_SUBCOMMANDS)
def test_implemented_cli_subcommands_emit_valid_json(subcommand: str) -> None:
    code, output = _run_cli_capture([subcommand, "--json", "--workspace", str(REPO_ROOT)])
    assert code == 0
    parsed = json.loads(output)
    assert isinstance(parsed, dict)


@pytest.mark.parametrize("planned_cmd", [name for name, _ in PLANNED_COMMANDS])
def test_planned_cli_subcommands_report_not_yet_implemented(planned_cmd: str) -> None:
    code, output = _run_cli_capture([planned_cmd])
    assert code == 1
    assert "not yet implemented" in output.lower()
    assert planned_cmd in output


def test_identity_migration_zero_openclone_references_in_active_targets() -> None:
    assert not (REPO_ROOT / "src" / "openclone").exists()

    pattern = re.compile(r"open[-_]?clone", re.IGNORECASE)
    active_files: list[Path] = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "SECURITY.md",
        REPO_ROOT / "pyproject.toml",
    ]
    for subdir in ("src/open_incursion", "src/security", "src/debugger"):
        root = REPO_ROOT / subdir
        assert root.is_dir(), f"Expected active directory to exist: {root}"
        for path in root.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                active_files.append(path)

    offenders: list[str] = []
    for file_path in active_files:
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        if pattern.search(text):
            offenders.append(str(file_path.relative_to(REPO_ROOT)))

    assert offenders == [], f"Unresolved openclone references found in: {offenders}"


def test_api_v1_endpoints_on_ephemeral_port() -> None:
    server = create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[:2]
        assert port > 0
        base = f"http://{host}:{port}"

        for endpoint in (
            "/api/v1/health",
            "/api/v1/overview",
            "/api/v1/mcp/servers",
            "/api/v1/mcp/core",
            "/api/v1/providers",
            "/api/v1/memory",
            "/api/v1/urls",
        ):
            status, payload = _http_json(f"{base}{endpoint}")
            assert status == 200, f"GET {endpoint} returned {status}"
            assert isinstance(payload, dict)

        with urllib.request.urlopen(f"{base}/api/v1/events?once=1", timeout=5) as resp:
            assert resp.status == 200
            assert "text/event-stream" in resp.headers.get("Content-Type", "")
            sse_body = resp.read().decode("utf-8")
            assert "event: connected" in sse_body

        status, plan_resp = _http_json(
            f"{base}/api/v1/planning/execute",
            method="POST",
            payload={
                "project_id": "cli-api-test-proj",
                "mode": "new_project",
                "title": "CLI API Test Plan",
                "requirements": ["REQ-CLI-API-1"],
            },
        )
        assert status == 200
        plan_id = plan_resp["plan"]["plan_id"]

        status, rev_resp = _http_json(
            f"{base}/api/v1/review/run",
            method="POST",
            payload={
                "project_id": "cli-api-test-proj",
                "artifact_id": plan_id,
                "fresh_context_available": True,
            },
        )
        assert status == 200
        assert rev_resp["independent_review_performed"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
