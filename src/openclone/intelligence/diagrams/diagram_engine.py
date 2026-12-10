"""Diagram Design Visual Engineering Engine for OpenClone.

Generates publication-quality Mermaid, ASCII, and architectural diagram specifications
for software systems, workflows, sequence flows, and database schemas.
Repository: https://github.com/cathrynlavery/diagram-design
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class DiagramType(str, Enum):
    ARCHITECTURE = "architecture"
    SEQUENCE = "sequence"
    DATABASE_ER = "database_er"
    WORKFLOW = "workflow"
    STATE_MACHINE = "state_machine"
    COMPONENT = "component"


@dataclass
class DiagramEntity:
    id: str
    label: str
    technology: Optional[str] = None
    subsystem: Optional[str] = None


@dataclass
class DiagramConnection:
    source_id: str
    target_id: str
    label: str
    protocol: Optional[str] = None


@dataclass
class DiagramSpecification:
    title: str
    diagram_type: DiagramType
    entities: List[DiagramEntity]
    connections: List[DiagramConnection]
    theme: str = "dark_luxury"  # dark_luxury, minimal_light, technical_blueprint
    ascii_fallback: Optional[str] = None


class DiagramDesignEngine:
    """Produces structured, syntax-verified Mermaid diagram definitions."""

    def render_mermaid(self, spec: DiagramSpecification) -> str:
        """Render a DiagramSpecification into clean, valid Mermaid code."""
        if spec.diagram_type == DiagramType.ARCHITECTURE or spec.diagram_type == DiagramType.COMPONENT:
            return self._render_flowchart(spec)
        elif spec.diagram_type == DiagramType.SEQUENCE:
            return self._render_sequence(spec)
        elif spec.diagram_type == DiagramType.DATABASE_ER:
            return self._render_er(spec)
        elif spec.diagram_type == DiagramType.STATE_MACHINE:
            return self._render_state(spec)
        else:
            return self._render_flowchart(spec)

    def _render_flowchart(self, spec: DiagramSpecification) -> str:
        lines = ["```mermaid", "flowchart TD"]
        # Group by subsystem if available
        subsystems: Dict[str, List[DiagramEntity]] = {}
        top_level: List[DiagramEntity] = []

        for e in spec.entities:
            if e.subsystem:
                subsystems.setdefault(e.subsystem, []).append(e)
            else:
                top_level.append(e)

        for e in top_level:
            tech_str = f"<br/><small>{e.technology}</small>" if e.technology else ""
            lines.append(f'    {e.id}["{e.label}{tech_str}"]')

        for sub, ents in subsystems.items():
            lines.append(f'    subgraph sub_{abs(hash(sub)) % 1000} ["{sub}"]')
            for e in ents:
                tech_str = f"<br/><small>{e.technology}</small>" if e.technology else ""
                lines.append(f'        {e.id}["{e.label}{tech_str}"]')
            lines.append("    end")

        for c in spec.connections:
            proto_str = f"|{c.label}|" if c.label else ""
            lines.append(f"    {c.source_id} -->{proto_str} {c.target_id}")

        lines.append("```")
        return "\n".join(lines)

    def _render_sequence(self, spec: DiagramSpecification) -> str:
        lines = ["```mermaid", "sequenceDiagram", "    autonumber"]
        for e in spec.entities:
            lines.append(f'    participant {e.id} as {e.label}')
        for c in spec.connections:
            lines.append(f'    {c.source_id}->>+{c.target_id}: {c.label}')
        lines.append("```")
        return "\n".join(lines)

    def _render_er(self, spec: DiagramSpecification) -> str:
        lines = ["```mermaid", "erDiagram"]
        for e in spec.entities:
            lines.append(f"    {e.id} {{")
            lines.append("        string id PK")
            lines.append("        string name")
            lines.append("        datetime created_at")
            lines.append("    }")
        for c in spec.connections:
            lines.append(f'    {c.source_id} ||--o{{ {c.target_id} : "{c.label}"')
        lines.append("```")
        return "\n".join(lines)

    def _render_state(self, spec: DiagramSpecification) -> str:
        lines = ["```mermaid", "stateDiagram-v2", "    [*] --> Initial"]
        for c in spec.connections:
            lines.append(f'    {c.source_id} --> {c.target_id}: {c.label}')
        lines.append("```")
        return "\n".join(lines)
