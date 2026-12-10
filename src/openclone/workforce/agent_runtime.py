"""OpenClone Agent Runtime: registration, discovery, lifecycle, capability validation, and governed execution."""
from __future__ import annotations

import enum
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.openclone.core.system import OpenCloneCore, SystemEvent
from src.openclone.harness.engine import HarnessEngine
from src.openclone.harness.policy import PermissionType


class AgentLifecycleState(str, enum.Enum):
    REGISTERED = "REGISTERED"
    CONFIGURED = "CONFIGURED"
    INITIALIZED = "INITIALIZED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    SHUTDOWN = "SHUTDOWN"
    FAILED = "FAILED"


@dataclass
class AgentContract:
    """Explicit capability and governance contract required for every runtime agent."""
    agent_id: str
    name: str
    description: str
    specialization: str
    required_skills: List[str] = field(default_factory=list)
    available_tools: List[str] = field(default_factory=list)
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)
    permission_requirements: List[PermissionType] = field(default_factory=lambda: [PermissionType.READ])
    evaluation_criteria: List[str] = field(default_factory=lambda: ["non_empty_output", "no_errors"])
    version: str = "1.0.0"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "specialization": self.specialization,
            "required_skills": list(self.required_skills),
            "available_tools": list(self.available_tools),
            "input_schema": dict(self.input_schema),
            "output_schema": dict(self.output_schema),
            "permission_requirements": [p.value for p in self.permission_requirements],
            "evaluation_criteria": list(self.evaluation_criteria),
            "version": self.version,
        }


@dataclass
class AgentInstance:
    contract: AgentContract
    state: AgentLifecycleState = AgentLifecycleState.REGISTERED
    config: Dict[str, Any] = field(default_factory=dict)
    handler: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None
    inbox: List[Dict[str, Any]] = field(default_factory=list)
    last_updated: float = field(default_factory=time.time)


class AgentRuntime:
    """Manages agent registration, discovery, lifecycle, communication, and governed execution."""

    def __init__(self, workspace_root: Optional[Path] = None, harness: Optional[HarnessEngine] = None):
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        self.harness = harness or HarnessEngine(self.workspace_root)
        self.core = OpenCloneCore(self.workspace_root)
        self._agents: Dict[str, AgentInstance] = {}
        self._lock = threading.Lock()

    def register(
        self,
        contract: AgentContract,
        handler: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> AgentInstance:
        if not contract.agent_id or not contract.name or not contract.specialization:
            raise ValueError("AgentContract requires agent_id, name, and specialization.")
        inst = AgentInstance(contract=contract, state=AgentLifecycleState.REGISTERED, handler=handler)
        self._agents[contract.agent_id] = inst
        self.core.event_bus.publish(SystemEvent("agent:registered", "agent_runtime", {"agent_id": contract.agent_id}))
        return inst

    def discover(self, specialization: Optional[str] = None, skill: Optional[str] = None) -> List[AgentContract]:
        results: List[AgentContract] = []
        for inst in self._agents.values():
            c = inst.contract
            if specialization and specialization.lower() not in c.specialization.lower():
                continue
            if skill and skill not in c.required_skills:
                continue
            results.append(c)
        return results

    def configure(self, agent_id: str, config: Dict[str, Any]) -> AgentInstance:
        inst = self._require(agent_id)
        inst.config.update(config)
        inst.state = AgentLifecycleState.CONFIGURED
        inst.last_updated = time.time()
        return inst

    def initialize(self, agent_id: str) -> AgentInstance:
        inst = self._require(agent_id)
        self.validate_capabilities(agent_id)
        inst.state = AgentLifecycleState.INITIALIZED
        inst.last_updated = time.time()
        self.core.event_bus.publish(SystemEvent("agent:initialized", "agent_runtime", {"agent_id": agent_id}))
        return inst

    def validate_capabilities(self, agent_id: str, approved: bool = False) -> Dict[str, Any]:
        inst = self._require(agent_id)
        missing_perms: List[str] = []
        for perm in inst.contract.permission_requirements:
            auth = self.harness.policy_enforcer.authorize_action(
                action=perm.value.lower(),
                risk_level="LOW",
                approved=approved,
                permission=perm,
            )
            if not auth["authorized"]:
                missing_perms.append(perm.value)
        if missing_perms:
            raise PermissionError(f"Agent '{agent_id}' lacks authorized permissions: {missing_perms}")
        return {"valid": True, "agent_id": agent_id, "skills": inst.contract.required_skills, "tools": inst.contract.available_tools}

    def execute(self, agent_id: str, payload: Dict[str, Any], approved: bool = False) -> Dict[str, Any]:
        with self._lock:
            inst = self._require(agent_id)
            self.validate_capabilities(agent_id, approved=approved)
            if inst.state != AgentLifecycleState.INITIALIZED:
                raise RuntimeError(f"Agent '{agent_id}' must be INITIALIZED before execute (current={inst.state.value}).")
            required_keys = inst.contract.input_schema.get("required", [])
            missing_keys = [k for k in required_keys if k not in payload]
            if missing_keys:
                raise ValueError(f"Agent '{agent_id}' payload missing required keys: {missing_keys}")
            inst.state = AgentLifecycleState.RUNNING
            inst.last_updated = time.time()
        try:
            self.harness.context.add_slice(f"agent-{agent_id}", "agent", f"agent={agent_id} spec={inst.contract.specialization}", pinned=False)
            if inst.handler is not None:
                result = inst.handler(payload)
            else:
                result = {"status": "COMPLETED", "agent_id": agent_id, "echo": payload}
            with self._lock:
                inst.state = AgentLifecycleState.INITIALIZED
                inst.last_updated = time.time()
            self.core.event_bus.publish(SystemEvent("agent:executed", "agent_runtime", {"agent_id": agent_id}))
            return result
        except Exception as exc:
            with self._lock:
                inst.state = AgentLifecycleState.FAILED
                inst.last_updated = time.time()
            raise RuntimeError(f"Agent '{agent_id}' execution failed: {exc}") from exc

    def send_message(self, from_agent: str, to_agent: str, message: Dict[str, Any]) -> None:
        with self._lock:
            self._require(from_agent)
            target = self._require(to_agent)
            if target.state == AgentLifecycleState.SHUTDOWN:
                raise RuntimeError(f"Cannot deliver message to shutdown agent '{to_agent}'.")
            target.inbox.append({"from": from_agent, "payload": message, "timestamp": time.time()})
        self.core.event_bus.publish(SystemEvent("agent:message", from_agent, {"to": to_agent}))

    def shutdown(self, agent_id: str) -> None:
        inst = self._require(agent_id)
        inst.state = AgentLifecycleState.SHUTDOWN
        inst.last_updated = time.time()
        self.core.event_bus.publish(SystemEvent("agent:shutdown", "agent_runtime", {"agent_id": agent_id}))

    def get_state(self, agent_id: str) -> AgentLifecycleState:
        return self._require(agent_id).state

    def _require(self, agent_id: str) -> AgentInstance:
        if agent_id not in self._agents:
            raise KeyError(f"Agent '{agent_id}' is not registered.")
        return self._agents[agent_id]
