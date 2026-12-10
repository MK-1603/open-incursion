"""Extensible command registry for the Open Incursion CLI."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from typing import Callable

CommandHandler = Callable[[argparse.Namespace], int]
ParserConfigurer = Callable[[argparse.ArgumentParser], None]

PLANNED_COMMANDS: tuple[tuple[str, str], ...] = (
    ("init", "Initialize a new Open Incursion workspace or project"),
    ("architecture", "Generate or inspect system architecture plans"),
    ("develop", "Run guided development planning workflows"),
    ("review", "Run independent code and plan reviews"),
    ("integrations", "Manage AI provider and external tool integrations"),
    ("memory", "Query and manage authoritative project memory"),
    ("projects", "Manage tracked Open Incursion projects"),
    ("repositories", "Inspect read-only repository audit targets"),
    ("config", "View and validate Open Incursion configuration"),
    ("test", "Run verification and regression test suites"),
    ("deploy", "Prepare deployment readiness checks"),
)


@dataclass(frozen=True)
class CommandSpec:
    """Metadata and handler binding for a registered CLI subcommand."""

    name: str
    description: str
    handler: CommandHandler
    implemented: bool = True
    category: str = "core"
    aliases: tuple[str, ...] = field(default_factory=tuple)
    configure_parser: ParserConfigurer | None = None


class CommandRegistry:
    """Extensible registry mapping CLI subcommand names to handlers."""

    def __init__(self) -> None:
        self._commands: dict[str, CommandSpec] = {}
        self._aliases: dict[str, str] = {}

    def register(self, spec: CommandSpec) -> None:
        """Register a command specification and any aliases."""
        self._commands[spec.name] = spec
        for alias in spec.aliases:
            self._aliases[alias] = spec.name

    def get(self, name: str) -> CommandSpec | None:
        """Look up a command by primary name or alias."""
        canonical = self._aliases.get(name, name)
        return self._commands.get(canonical)

    def list_commands(self, *, implemented_only: bool = False) -> list[CommandSpec]:
        """Return registered commands sorted by implementation status and name."""
        specs = list(self._commands.values())
        if implemented_only:
            specs = [s for s in specs if s.implemented]
        return sorted(specs, key=lambda s: (not s.implemented, s.name))

    def implemented_commands(self) -> list[CommandSpec]:
        """Return all implemented commands."""
        return self.list_commands(implemented_only=True)

    def planned_commands(self) -> list[CommandSpec]:
        """Return all planned (not yet implemented) commands."""
        return sorted((s for s in self._commands.values() if not s.implemented), key=lambda s: s.name)


def build_default_registry(
    handlers: dict[str, CommandHandler],
    *,
    parser_configurers: dict[str, ParserConfigurer] | None = None,
    planned_handler: CommandHandler | None = None,
) -> CommandRegistry:
    """Construct the default Open Incursion CommandRegistry."""
    registry = CommandRegistry()
    configurers = parser_configurers or {}

    implemented_defs: tuple[tuple[str, str, str], ...] = (
        ("platform", "Start the browser-first Platform HTTP server and UI", "platform"),
        ("version", "Print the Open Incursion version", "core"),
        ("status", "Show workspace, platform, and capability status", "diagnostics"),
        ("doctor", "Run environment and package health checks", "diagnostics"),
        ("agents", "List discovered Open Incursion agents", "capabilities"),
        ("skills", "List discovered Open Incursion skills", "capabilities"),
        ("workflows", "List discovered Open Incursion workflows", "capabilities"),
        ("mcp", "Show MCP server registry and Core MCP status", "capabilities"),
        ("security", "Run SaaS security controls and RBAC diagnostics", "security"),
        ("debug", "Inspect 15-component debugger overview and diagnostics", "diagnostics"),
    )

    for name, description, category in implemented_defs:
        if name not in handlers:
            raise KeyError(f"Missing handler for implemented command: {name!r}")
        registry.register(
            CommandSpec(
                name=name,
                description=description,
                handler=handlers[name],
                implemented=True,
                category=category,
                configure_parser=configurers.get(name),
            )
        )

    def _default_planned(args: argparse.Namespace) -> int:
        cmd_name = getattr(args, "command", "unknown")
        print(f"Command '{cmd_name}' is planned but not yet implemented in Open Incursion.")
        return 1

    fallback = planned_handler or _default_planned
    for name, description in PLANNED_COMMANDS:
        registry.register(
            CommandSpec(
                name=name,
                description=f"{description} (not yet implemented)",
                handler=handlers.get(name, fallback),
                implemented=False,
                category="planned",
            )
        )

    return registry
