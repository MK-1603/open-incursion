"""Ecosystem Specialist Agents: registers 13 domain agents into AgentRuntime for Harness execution."""
from __future__ import annotations

from typing import List

from src.openclone.harness.policy import PermissionType
from src.openclone.workforce.agent_runtime import AgentContract, AgentRuntime


ECOSYSTEM_AGENT_SPECS = [
    ("software-architecture-agent", "Software Architecture Agent", "software-architecture", ["architecture-design"], ["openclone-mcp"], [PermissionType.READ]),
    ("frontend-agent", "Frontend Development Agent", "frontend-engineering", ["frontend-engineering", "ui-ux-engineering"], ["npm", "pytest"], [PermissionType.READ, PermissionType.WRITE]),
    ("backend-agent", "Backend Development Agent", "backend-engineering", ["backend-engineering", "api-engineering"], ["pytest", "python"], [PermissionType.READ, PermissionType.WRITE, PermissionType.EXECUTE]),
    ("database-agent", "Database Engineering Agent", "database-engineering", ["database-engineering"], ["sqlite", "pytest"], [PermissionType.READ, PermissionType.WRITE]),
    ("ai-engineering-agent", "AI Engineering Agent", "ai-engineering", ["ai-engineering", "agent-engineering"], ["openclone-mcp", "context7"], [PermissionType.READ, PermissionType.EXECUTE]),
    ("prompt-engineering-agent", "Prompt Engineering Agent", "prompt-engineering", ["ai-engineering"], ["prompt-engine"], [PermissionType.READ]),
    ("ml-engineering-agent", "ML Engineering Agent", "machine-learning-engineering", ["ai-engineering", "data-engineering"], ["ml-engine", "pytest"], [PermissionType.READ, PermissionType.WRITE, PermissionType.EXECUTE]),
    ("data-science-agent", "Data Science Agent", "data-science", ["data-engineering"], ["data-science-engine"], [PermissionType.READ, PermissionType.EXECUTE]),
    ("data-engineering-agent", "Data Engineering Agent", "data-engineering", ["data-engineering", "database-engineering"], ["data-engineering-engine"], [PermissionType.READ, PermissionType.WRITE]),
    ("mlops-agent", "MLOps Agent", "mlops-engineering", ["devops-engineering", "ai-engineering"], ["mlops-engine", "pytest"], [PermissionType.READ, PermissionType.EXECUTE]),
    ("security-agent", "Security Engineering Agent", "security-engineering", ["security-engineering", "saas-security-baseline"], ["scan_secrets"], [PermissionType.READ]),
    ("test-qa-agent", "Testing & QA Agent", "testing-engineering", ["testing-verification"], ["pytest"], [PermissionType.READ, PermissionType.EXECUTE]),
    ("research-engineering-agent", "Research Engineering Agent", "research-engineering", ["reverse-engineering", "testing-verification"], ["research-adapters"], [PermissionType.READ]),
]


def register_ecosystem_agents(runtime: AgentRuntime) -> List[str]:
    """Register and initialize all 13 specialist ecosystem agents into AgentRuntime."""
    registered: List[str] = []
    for agent_id, name, spec, skills, tools, perms in ECOSYSTEM_AGENT_SPECS:
        contract = AgentContract(
            agent_id=agent_id,
            name=name,
            description=f"OpenClone specialist agent for {spec}",
            specialization=spec,
            required_skills=list(skills),
            available_tools=list(tools),
            input_schema={"type": "object", "required": ["task"]},
            output_schema={"type": "object", "required": ["status"]},
            permission_requirements=list(perms),
            evaluation_criteria=["schema_valid", "harness_verified"],
        )
        runtime.register(contract)
        runtime.initialize(agent_id)
        registered.append(agent_id)
    return registered
