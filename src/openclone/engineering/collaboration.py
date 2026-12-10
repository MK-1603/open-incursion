"""Engineering Collaboration Engine coordinating cross-agent handoffs and contracts via Master Orchestrator."""
from __future__ import annotations

import enum
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from src.openclone.engineering.task_routing import TaskRoutingResult


class HandoffStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"


@dataclass
class CollaborationContract:
    """Explicit handoff agreement between sending and receiving engineering agents."""
    contract_id: str = field(default_factory=lambda: f"collab-{uuid.uuid4().hex[:8]}")
    sending_agent: str = "agent-project-intelligence-architect"
    receiving_agent: str = "agent-backend-architect"
    task_reference: str = "task-001"
    required_inputs: List[str] = field(default_factory=list)
    expected_outputs: List[str] = field(default_factory=list)
    acceptance_criteria: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    verification_requirements: List[str] = field(default_factory=list)
    handoff_status: HandoffStatus = HandoffStatus.PENDING
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["handoff_status"] = self.handoff_status.value
        return d


class EngineeringCollaborationEngine:
    """Plans, validates, and tracks agent-to-agent handoffs under central orchestration."""

    def __init__(self):
        self._contracts: Dict[str, CollaborationContract] = {}

    def plan_handoffs(self, routing: TaskRoutingResult, task_reference: str = "task-001") -> List[CollaborationContract]:
        """Generate ordered agent handoff contracts matching routed architecture -> build -> verify stages."""
        contracts: List[CollaborationContract] = []
        lead_agent = "agent-project-intelligence-architect"
        primary_agents = [
            ag for r in routing.primary_roles for ag in routing.role_agent_map.get(r, [])
        ] or ["agent-backend-architect"]
        primary_agents = list(dict.fromkeys(primary_agents))

        verifier_agents = [
            ag for r in routing.verification_roles for ag in routing.role_agent_map.get(r, [])
        ] or ["agent-independent-verifier"]
        verifier_agent = verifier_agents[0]

        prev_ids: List[str] = []
        for idx, agent_id in enumerate(primary_agents, start=1):
            c = CollaborationContract(
                sending_agent=lead_agent if idx == 1 else primary_agents[idx - 2],
                receiving_agent=agent_id,
                task_reference=f"{task_reference}:step-{idx}",
                required_inputs=["Validated architecture specification" if idx == 1 else f"Outputs from {primary_agents[idx - 2]}"],
                expected_outputs=[f"Verified implementation artifacts for {routing.task_category}"],
                acceptance_criteria=[
                    f"Satisfies skills: {', '.join(routing.required_skills[:4]) or 'core engineering standard'}",
                    "Zero security policy or boundary violations",
                ],
                dependencies=list(prev_ids),
                verification_requirements=[f"Independent review by {verifier_agent}"],
            )
            self._contracts[c.contract_id] = c
            contracts.append(c)
            prev_ids = [c.contract_id]

        # Final handoff to independent verifier
        final_handoff = CollaborationContract(
            sending_agent=primary_agents[-1],
            receiving_agent=verifier_agent,
            task_reference=f"{task_reference}:verify",
            required_inputs=[f"Completed artifacts and test evidence from {primary_agents[-1]}"],
            expected_outputs=["Signed independent verification report"],
            acceptance_criteria=["100% pass rate on targeted & regression tests", "Audit ledger chain verified"],
            dependencies=list(prev_ids),
            verification_requirements=["Goldfish independent verification pass"],
        )
        self._contracts[final_handoff.contract_id] = final_handoff
        contracts.append(final_handoff)
        return contracts

    def transition_handoff(self, contract_id: str, new_status: HandoffStatus, notes: str = "") -> CollaborationContract:
        contract = self._contracts.get(contract_id)
        if not contract:
            raise KeyError(f"Unknown collaboration contract '{contract_id}'.")

        # Prevent accepting/completing if upstream contract dependencies failed/blocked
        if new_status in (HandoffStatus.IN_PROGRESS, HandoffStatus.COMPLETED, HandoffStatus.ACCEPTED):
            for dep_id in contract.dependencies:
                dep = self._contracts.get(dep_id)
                if dep and dep.handoff_status not in (HandoffStatus.COMPLETED, HandoffStatus.ACCEPTED):
                    raise ValueError(f"Cannot advance '{contract_id}': upstream contract '{dep_id}' is {dep.handoff_status.value}.")

        contract.handoff_status = new_status
        if notes:
            contract.notes = notes
        return contract

    def list_contracts(self) -> List[CollaborationContract]:
        return list(self._contracts.values())
