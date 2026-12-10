"""Unified Agent and Skill Registry.

Discovers and normalizes Open Incursion agents and skills into structured,
schema-validated platform records without duplicating capabilities.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class AgentRecord:
    id: str
    name: str
    description: str
    capabilities: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    skills: List[str] = field(default_factory=list)
    tool_permissions: List[str] = field(default_factory=list)
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)
    execution_rules: List[str] = field(default_factory=list)
    validation_rules: List[str] = field(default_factory=list)
    source_path: str = ""


@dataclass
class SkillRecord:
    id: str
    name: str
    description: str
    trigger: str = "manual_or_orchestrator"
    inputs: Dict[str, Any] = field(default_factory=dict)
    instructions: str = ""
    dependencies: List[str] = field(default_factory=list)
    permissions: List[str] = field(default_factory=list)
    outputs: Dict[str, Any] = field(default_factory=dict)
    version: str = "1.0.0"
    source_path: str = ""


class UnifiedRegistry:
    """Dynamic discovery and deduplicated registry for agents and skills."""

    def __init__(self, workspace_root: Path):
        self.workspace_root = workspace_root.resolve()

    def discover_agents(self, limit: int = 200) -> List[AgentRecord]:
        """Discover agent definitions from agents/ and .agents/ without duplicates."""
        seen: Dict[str, AgentRecord] = {}
        for base_name in ("agents", ".agents"):
            base = self.workspace_root / base_name
            if not base.is_dir():
                continue
            for p in sorted(base.rglob("*.md")):
                if p.name.lower() == "readme.md":
                    continue
                agent_id = p.stem.lower().replace(" ", "-")
                if agent_id in seen:
                    continue
                first_line = self._extract_summary(p)
                seen[agent_id] = AgentRecord(
                    id=agent_id,
                    name=p.stem.replace("-", " ").replace("_", " ").title(),
                    description=first_line,
                    capabilities=["planning", "analysis"],
                    tool_permissions=["read_only_default"],
                    execution_rules=["evidence_based", "planning_boundary"],
                    validation_rules=["schema_check"],
                    source_path=p.relative_to(self.workspace_root).as_posix(),
                )
                if len(seen) >= limit:
                    break
        return list(seen.values())

    def discover_skills(self, limit: int = 200) -> List[SkillRecord]:
        """Discover skill definitions from skills/ without duplicates."""
        seen: Dict[str, SkillRecord] = {}
        skills_dir = self.workspace_root / "skills"
        if skills_dir.is_dir():
            for p in sorted(skills_dir.rglob("SKILL.md")):
                skill_id = p.parent.name.lower().replace(" ", "-")
                if skill_id in seen:
                    continue
                seen[skill_id] = SkillRecord(
                    id=skill_id,
                    name=p.parent.name.replace("-", " ").replace("_", " ").title(),
                    description=self._extract_summary(p),
                    permissions=["platform_policy_checked"],
                    source_path=p.relative_to(self.workspace_root).as_posix(),
                )
                if len(seen) >= limit:
                    break
        return list(seen.values())

    def summary(self) -> Dict[str, Any]:
        agents = self.discover_agents(limit=500)
        skills = self.discover_skills(limit=500)
        return {
            "agent_count": len(agents),
            "skill_count": len(skills),
            "agents": [asdict(a) for a in agents[:50]],
            "skills": [asdict(s) for s in skills[:50]],
        }

    @staticmethod
    def _extract_summary(path: Path) -> str:
        try:
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = line.strip().lstrip("#").strip()
                if s and not s.startswith("---"):
                    return s[:160]
        except OSError:
            pass
        return "Registered capability"
