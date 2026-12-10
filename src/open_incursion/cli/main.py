"""Primary CLI entrypoint for Open Incursion."""

from __future__ import annotations

import argparse
import importlib
import json
import platform as std_platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from src.open_incursion import __version__
from src.open_incursion.cli.registry import (
    CommandRegistry,
    build_default_registry,
)
from src.open_incursion.platform.server import main as platform_server_main

_ENV_MAP: dict[str, str] = {
    "development": "dev",
    "dev": "dev",
    "production": "prod",
    "prod": "prod",
}


def _workspace_root(args: argparse.Namespace) -> Path:
    raw = getattr(args, "workspace", None)
    return Path(raw).resolve() if raw else Path.cwd().resolve()


def _emit(payload: dict[str, Any], *, as_json: bool, title: str | None = None) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, default=str))
        return
    if title:
        print(title)
    for key, value in payload.items():
        if isinstance(value, (dict, list)):
            print(f"{key}: {json.dumps(value, default=str)}")
        else:
            print(f"{key}: {value}")


def _add_platform_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8787, help="Bind port (default: 8787)")
    parser.add_argument(
        "--env",
        choices=("development", "dev", "production", "prod"),
        default="development",
        help="Runtime environment (default: development)",
    )


def _add_json_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument("--workspace", default=None, help="Target workspace path (default: cwd)")


def _handle_platform(args: argparse.Namespace) -> int:
    mapped_env = _ENV_MAP[args.env]
    return platform_server_main(
        [
            "--host",
            str(args.host),
            "--port",
            str(args.port),
            "--env",
            mapped_env,
        ]
    )


def _handle_version(_args: argparse.Namespace) -> int:
    print(f"Open Incursion {__version__}")
    return 0


def _git_branch(workspace: Path) -> str:
    try:
        branch = subprocess.check_output(
            ["git", "-C", str(workspace), "branch", "--show-current"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return branch or "unborn"
    except Exception:
        return "unknown"


def _handle_status(args: argparse.Namespace) -> int:
    from src.open_incursion.engine.master import MasterOrchestrator
    from src.open_incursion.registries.unified import UnifiedRegistry
    from src.open_incursion.workflows.service import WorkflowService

    workspace = _workspace_root(args)
    registry = UnifiedRegistry(workspace)
    workflows = WorkflowService(workspace)
    orch = MasterOrchestrator()

    agents = registry.discover_agents()
    skills = registry.discover_skills()
    wf_list = workflows.list_workflows()
    mcp_servers = orch.get_mcp_servers_status()
    sec_overview = orch.security_overview()
    dbg_overview = orch.debugger_overview()

    payload = {
        "product": "Open Incursion",
        "version": __version__,
        "workspace": str(workspace),
        "branch": _git_branch(workspace),
        "agents_count": len(agents),
        "skills_count": len(skills),
        "workflows_count": len(wf_list),
        "mcp_servers_count": len(mcp_servers),
        "security_controls_count": sec_overview.get("controls_total", 0),
        "debugger_components_count": dbg_overview.get("total_components", 0),
    }
    _emit(payload, as_json=getattr(args, "json", False), title=f"Open Incursion {__version__} Status")
    return 0


def _handle_doctor(args: argparse.Namespace) -> int:
    workspace = _workspace_root(args)
    checks: dict[str, Any] = {
        "python_version": std_platform.python_version(),
        "platform": std_platform.platform(),
        "workspace_exists": workspace.is_dir(),
        "git_available": shutil.which("git") is not None,
        "node_available": shutil.which("node") is not None,
    }
    packages = ("src.open_incursion", "src.security", "src.debugger")
    import_ok = True
    package_status: dict[str, str] = {}
    for pkg in packages:
        try:
            importlib.import_module(pkg)
            package_status[pkg] = "ok"
        except Exception as exc:  # pragma: no cover - defensive check
            import_ok = False
            package_status[pkg] = f"error: {exc}"

    checks["packages"] = package_status
    checks["healthy"] = bool(checks["workspace_exists"] and import_ok)
    _emit(checks, as_json=getattr(args, "json", False), title="Open Incursion Doctor")
    return 0 if checks["healthy"] else 1


def _handle_agents(args: argparse.Namespace) -> int:
    from src.open_incursion.registries.unified import UnifiedRegistry

    workspace = _workspace_root(args)
    agents = UnifiedRegistry(workspace).discover_agents()
    if getattr(args, "json", False):
        print(json.dumps({"count": len(agents), "agents": [a.__dict__ for a in agents]}, indent=2))
        return 0
    print(f"Discovered {len(agents)} agents in {workspace}:")
    for agent in agents:
        print(f"  - {agent.id}: {agent.description}")
    return 0


def _handle_skills(args: argparse.Namespace) -> int:
    from src.open_incursion.registries.unified import UnifiedRegistry

    workspace = _workspace_root(args)
    skills = UnifiedRegistry(workspace).discover_skills()
    if getattr(args, "json", False):
        print(json.dumps({"count": len(skills), "skills": [s.__dict__ for s in skills]}, indent=2))
        return 0
    print(f"Discovered {len(skills)} skills in {workspace}:")
    for skill in skills:
        print(f"  - {skill.id}: {skill.description}")
    return 0


def _handle_workflows(args: argparse.Namespace) -> int:
    from src.open_incursion.workflows.service import WorkflowService

    workspace = _workspace_root(args)
    items = WorkflowService(workspace).list_workflows()
    if getattr(args, "json", False):
        print(json.dumps({"count": len(items), "workflows": items}, indent=2))
        return 0
    print(f"Discovered {len(items)} workflows in {workspace}:")
    for item in items:
        print(f"  - {item['id']} ({item['path']})")
    return 0


def _handle_mcp(args: argparse.Namespace) -> int:
    from src.open_incursion.engine.master import MasterOrchestrator

    orch = MasterOrchestrator()
    servers = orch.get_mcp_servers_status()
    core_tools = orch.core_mcp_server.list_tools()
    payload = {
        "core_mcp_tools": core_tools,
        "servers": servers,
    }
    _emit(payload, as_json=getattr(args, "json", False), title="Open Incursion MCP Status")
    return 0


def _handle_security(args: argparse.Namespace) -> int:
    from src.security import RbacDebugger, SecurityReviewEngine

    workspace = _workspace_root(args)
    engine = SecurityReviewEngine(workspace_root=workspace)
    rbac = RbacDebugger()
    payload = {
        "overview": engine.get_overview(),
        "controls": engine.evaluate_all_controls(),
        "rbac_scenarios": rbac.run_all_scenarios(),
    }
    if getattr(args, "json", False):
        print(json.dumps(payload, indent=2, default=str))
        return 0
    overview = payload["overview"]
    controls = payload["controls"]
    rbac_summary = payload["rbac_scenarios"]
    print(f"Open Incursion Security ({overview.get('controls_total', 0)} controls):")
    print(f"  controls_summary: {json.dumps(controls.get('summary', controls), default=str)}")
    print(f"  rbac_scenarios: {json.dumps(rbac_summary.get('summary', rbac_summary), default=str)}")
    return 0


def _handle_debug(args: argparse.Namespace) -> int:
    from src.debugger import MasterDebugger

    workspace = _workspace_root(args)
    dbg = MasterDebugger(workspace_root=workspace)
    overview = dbg.get_overview()
    _emit(overview, as_json=getattr(args, "json", False), title="Open Incursion Debugger Overview")
    return 0


def _handle_planned(args: argparse.Namespace) -> int:
    cmd_name = getattr(args, "command", "unknown")
    print(f"Command '{cmd_name}' is not yet implemented (planned for a future Open Incursion release).")
    return 1


def create_registry() -> CommandRegistry:
    """Build the default Open Incursion CLI CommandRegistry."""
    handlers = {
        "platform": _handle_platform,
        "version": _handle_version,
        "status": _handle_status,
        "doctor": _handle_doctor,
        "agents": _handle_agents,
        "skills": _handle_skills,
        "workflows": _handle_workflows,
        "mcp": _handle_mcp,
        "security": _handle_security,
        "debug": _handle_debug,
    }
    configurers = {
        "platform": _add_platform_options,
        "status": _add_json_option,
        "doctor": _add_json_option,
        "agents": _add_json_option,
        "skills": _add_json_option,
        "workflows": _add_json_option,
        "mcp": _add_json_option,
        "security": _add_json_option,
        "debug": _add_json_option,
    }
    return build_default_registry(
        handlers,
        parser_configurers=configurers,
        planned_handler=_handle_planned,
    )


def build_parser(registry: CommandRegistry | None = None) -> argparse.ArgumentParser:
    """Build the root ArgumentParser from the given CommandRegistry."""
    reg = registry or create_registry()
    parser = argparse.ArgumentParser(
        prog="open-incursion",
        description=f"Open Incursion {__version__} — Planning-first engineering intelligence platform.",
    )
    parser.add_argument(
        "--version",
        "-V",
        action="version",
        version=f"Open Incursion {__version__}",
    )
    _add_platform_options(parser)

    subparsers = parser.add_subparsers(dest="command", metavar="<command>")
    for spec in reg.list_commands():
        sub = subparsers.add_parser(spec.name, help=spec.description, description=spec.description)
        if spec.configure_parser is not None:
            spec.configure_parser(sub)
        sub.set_defaults(_spec=spec)
    return parser


def main(argv: list[str] | None = None, *, registry: CommandRegistry | None = None) -> int:
    """CLI entrypoint for `open-incursion`."""
    reg = registry or create_registry()
    parser = build_parser(reg)
    args = parser.parse_args(argv)

    spec = getattr(args, "_spec", None)
    if spec is None:
        return _handle_platform(args)
    return spec.handler(args)


if __name__ == "__main__":
    sys.exit(main())
