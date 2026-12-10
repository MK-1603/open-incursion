"""OpenClone Master Agent Engine (Phase 1 & Phase 19 Integration).

Primary intelligence and orchestration authority coordinating:
- Intent recognition, goal & task classification, dynamic planning & decomposition
- Dynamic execution pattern selection (Single, Sequential, Parallel, Hierarchical, Collaborative, Iterative, Event-driven)
- On-demand specialist instantiation, A2A handoffs, context/memory retrieval, and feedback reporting
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
import time
from typing import Any, Callable, Dict, List, Optional
import uuid

from src.openclone.evolution.engine import EvolutionEngine
from src.openclone.harness.engine import HarnessEngine
from src.openclone.orchestration.master import UniversalMasterOrchestrator
from src.openclone.workforce.a2a import A2AAgentCard, A2ABus
from src.openclone.workforce.agent_runtime import AgentRuntime
from src.openclone.workforce.specialist_catalog import SpecialistCatalog


class ExecutionPattern(str, Enum):
    SINGLE_AGENT = "SINGLE_AGENT"
    SEQUENTIAL = "SEQUENTIAL"
    PARALLEL = "PARALLEL"
    HIERARCHICAL = "HIERARCHICAL"
    COLLABORATIVE = "COLLABORATIVE"
    ITERATIVE = "ITERATIVE"
    EVENT_DRIVEN = "EVENT_DRIVEN"


@dataclass
class MasterExecutionPlan:
    plan_id: str
    goal: str
    intent: str
    complexity: str  # SIMPLE, MODERATE, COMPLEX
    pattern: ExecutionPattern
    steps: List[Dict[str, Any]]
    selected_agents: List[str]
    selected_tools: List[str]
    requires_human_approval: bool = False


class MasterAgentEngine:
    """Central Master Agent coordinating intelligence, execution, verification & evolution feedback."""

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        evolution: Optional[EvolutionEngine] = None,
    ):
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        self.orchestrator = UniversalMasterOrchestrator(self.workspace_root)
        self.evolution = evolution or EvolutionEngine(self.workspace_root)
        self.harness = HarnessEngine(self.workspace_root)
        self.runtime = AgentRuntime(self.workspace_root)
        self.catalog = SpecialistCatalog()
        self.a2a = A2ABus()
        self.a2a.register_card(
            A2AAgentCard(
                agent_id="master-agent",
                name="OpenClone Master Agent",
                description="Primary orchestration authority",
                version="2.0.0",
                capabilities=["planning", "routing", "verification", "synthesis"],
            )
        )
        self.execution_history: List[Dict[str, Any]] = []

    def recognize_intent(self, prompt: str) -> Dict[str, str]:
        p = prompt.lower()
        if any(k in p for k in ("security", "audit", "cve", "vulnerability")):
            return {"intent": "SECURITY_AUDIT", "domain": "security"}
        if any(k in p for k in ("deploy", "release", "ci/cd", "docker")):
            return {"intent": "DEPLOYMENT", "domain": "devops"}
        if any(k in p for k in ("ui", "design", "frontend", "css", "dashboard")):
            return {"intent": "FRONTEND_UI", "domain": "frontend"}
        if any(k in p for k in ("research", "discover", "compare", "evaluate")):
            return {"intent": "RESEARCH", "domain": "research"}
        if any(k in p for k in ("build", "implement", "api", "database", "feature", "multi")):
            return {"intent": "ENGINEERING_BUILD", "domain": "backend"}
        return {"intent": "GENERAL_ASSISTANCE", "domain": "general"}

    def plan_request(self, prompt: str, force_pattern: Optional[ExecutionPattern] = None) -> MasterExecutionPlan:
        """Classify task, select minimal needed agents, and choose execution pattern."""
        rec = self.recognize_intent(prompt)
        words = len(prompt.split())
        is_multi_stage = words > 10 or any(
            k in prompt.lower() for k in ("and ", "then ", "multi", "end-to-end", "full-stack", "audit", "deploy")
        )
        requires_approval = any(k in prompt.lower() for k in ("production", "deploy", "delete", "migrate"))

        if force_pattern:
            pattern = force_pattern
        elif not is_multi_stage:
            pattern = ExecutionPattern.SINGLE_AGENT
        elif "parallel" in prompt.lower():
            pattern = ExecutionPattern.PARALLEL
        elif "iterative" in prompt.lower() or "repair" in prompt.lower():
            pattern = ExecutionPattern.ITERATIVE
        else:
            pattern = ExecutionPattern.SEQUENTIAL

        domain = rec["domain"]
        agent_map = {
            "security": ["security-engineer-agent", "code-review-agent"],
            "devops": ["devops-engineer-agent", "qa-engineer-agent"],
            "frontend": ["ui-designer-agent", "frontend-developer-agent"],
            "research": ["research-agent", "knowledge-management-agent"],
            "backend": ["software-architect-agent", "backend-developer-agent", "automation-testing-agent"],
            "general": ["research-agent"],
        }
        candidates = agent_map.get(domain, ["research-agent"])
        selected = [candidates[0]] if pattern == ExecutionPattern.SINGLE_AGENT else candidates

        steps = [
            {
                "step_index": idx + 1,
                "agent_id": aid,
                "action": f"Execute {rec['intent']} stage {idx + 1}",
                "depends_on": [] if pattern == ExecutionPattern.PARALLEL or idx == 0 else [idx],
            }
            for idx, aid in enumerate(selected)
        ]

        return MasterExecutionPlan(
            plan_id=f"mplan-{uuid.uuid4().hex[:8]}",
            goal=prompt,
            intent=rec["intent"],
            complexity="COMPLEX" if is_multi_stage else "SIMPLE",
            pattern=pattern,
            steps=steps,
            selected_agents=selected,
            selected_tools=["openclone-mcp", "pytest"],
            requires_human_approval=requires_approval,
        )

    def execute_task(
        self,
        prompt: str,
        handlers: Optional[Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]]] = None,
        approved: bool = False,
        force_pattern: Optional[ExecutionPattern] = None,
    ) -> Dict[str, Any]:
        """Execute a planned request with on-demand agent instantiation, A2A handoffs & feedback."""
        t0 = time.perf_counter()
        task_id = f"mtask-{uuid.uuid4().hex[:8]}"
        plan = self.plan_request(prompt, force_pattern=force_pattern)

        if plan.requires_human_approval and not approved:
            return {
                "task_id": task_id,
                "status": "BLOCKED_APPROVAL_REQUIRED",
                "plan": asdict(plan),
                "results": [],
            }

        # Retrieve relevant knowledge context
        knowledge_hits = self.evolution.knowledge.search(prompt[:40], limit=3)

        step_results: List[Dict[str, Any]] = []
        overall_ok = True

        for step in plan.steps:
            aid = step["agent_id"]
            self.catalog.instantiate_on_demand(aid, self.runtime)
            tmpl = self.catalog.get_template(aid)
            self.a2a.register_card(
                A2AAgentCard(
                    agent_id=aid,
                    name=tmpl.name if tmpl else aid,
                    description=tmpl.purpose if tmpl else "",
                    version=tmpl.version if tmpl else "1.0.0",
                    skills=tmpl.required_skills if tmpl else [],
                )
            )
            self.a2a.send_message(
                sender_id="master-agent",
                recipient_id=aid,
                task_id=task_id,
                payload={"goal": prompt, "step": step, "knowledge_refs": len(knowledge_hits)},
            )

            s0 = time.perf_counter()
            try:
                if handlers and aid in handlers:
                    out = handlers[aid]({"task": prompt, "step": step, "knowledge": knowledge_hits})
                else:
                    out = {
                        "status": "SUCCEEDED",
                        "agent_id": aid,
                        "summary": f"Completed {step['action']} using {aid}",
                    }
                ok = out.get("status", "SUCCEEDED") != "FAILED"
                s_latency = round((time.perf_counter() - s0) * 1000.0, 2)
                self.evolution.feedback.record_execution(
                    agent_id=aid,
                    task_id=task_id,
                    success=ok,
                    latency_ms=s_latency,
                    token_count=len(prompt.split()) * 4,
                )
                step_results.append({"step": step["step_index"], "agent_id": aid, "output": out, "latency_ms": s_latency})
                if not ok:
                    overall_ok = False
            except Exception as exc:
                overall_ok = False
                s_latency = round((time.perf_counter() - s0) * 1000.0, 2)
                self.evolution.feedback.record_execution(
                    agent_id=aid,
                    task_id=task_id,
                    success=False,
                    latency_ms=s_latency,
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                )
                step_results.append({"step": step["step_index"], "agent_id": aid, "error": str(exc)})
            finally:
                self.a2a.complete_handoff("master-agent", aid)

        total_latency = round((time.perf_counter() - t0) * 1000.0, 2)
        summary = {
            "task_id": task_id,
            "status": "SUCCEEDED" if overall_ok else "FAILED",
            "pattern": plan.pattern.value,
            "intent": plan.intent,
            "selected_agents": plan.selected_agents,
            "steps_completed": len(step_results),
            "results": step_results,
            "a2a_messages": len(self.a2a.get_history(task_id)),
            "knowledge_context_used": len(knowledge_hits),
            "total_latency_ms": total_latency,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
        self.execution_history.append(summary)
        return summary
