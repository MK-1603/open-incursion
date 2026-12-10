"""Master Debugger Orchestrator.

Coordinates all 12 specialized domain debuggers, RootCauseAnalyzer, and
RegressionVerificationEngine to provide end-to-end problem detection,
evidence collection, safe reproduction, root cause analysis, impact
explanation, fix recommendations, controlled patch proposals, and verification.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.debugger.regression import (
    RegressionVerificationEngine,
    TestExecutionResult,
    VerificationReport,
)
from src.debugger.root_cause import (
    PatchProposal,
    RootCauseAnalyzer,
    RootCauseReport,
)
from src.debugger.specialized import (
    AgentDebugger,
    ApiDebugger,
    BaseDebugger,
    CodeDebugger,
    DatabaseDebugger,
    DependencyDebugger,
    DiagnosticResult,
    IntegrationDebugger,
    McpDebugger,
    PerformanceDebugger,
    RuntimeDebugger,
    SecurityDebugger,
    UiDebugger,
    WorkflowDebugger,
)


class MasterDebugger:
    """Authoritative orchestrator for the 15-component Open Incursion Debugger."""

    def __init__(self, workspace_root: Optional[Path] = None) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.root_cause_analyzer = RootCauseAnalyzer()
        self.regression_engine = RegressionVerificationEngine()
        self._debuggers: Dict[str, BaseDebugger] = {}
        self._sessions: List[Dict[str, Any]] = []
        self._proposals: Dict[str, PatchProposal] = {}

        for dbg in (
            CodeDebugger(),
            RuntimeDebugger(),
            ApiDebugger(),
            DatabaseDebugger(),
            IntegrationDebugger(),
            McpDebugger(),
            AgentDebugger(),
            WorkflowDebugger(),
            SecurityDebugger(),
            PerformanceDebugger(),
            DependencyDebugger(),
            UiDebugger(),
        ):
            self.register_debugger(dbg)

    def register_debugger(self, debugger: BaseDebugger) -> None:
        """Register a specialized debugger by its domain key."""
        self._debuggers[debugger.domain] = debugger

    def get_debugger(self, domain: str) -> Optional[BaseDebugger]:
        """Retrieve a specialized debugger by domain name."""
        return self._debuggers.get(domain.lower())

    def list_debuggers(self) -> List[Dict[str, str]]:
        """List all registered specialized debuggers and core engines."""
        items = [
            {"name": dbg.name, "domain": dbg.domain, "role": "specialized"}
            for dbg in self._debuggers.values()
        ]
        items.extend([
            {"name": "RootCauseAnalyzer", "domain": "root_cause", "role": "analysis"},
            {"name": "RegressionVerificationEngine", "domain": "regression", "role": "verification"},
            {"name": "MasterDebugger", "domain": "master", "role": "orchestrator"},
        ])
        return items

    def select_debuggers(
        self,
        domains: Optional[List[str]] = None,
        target: Any = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> List[BaseDebugger]:
        """Select relevant specialized debuggers explicitly or via target/context clues."""
        if domains:
            selected = [self._debuggers[d.lower()] for d in domains if d.lower() in self._debuggers]
            if selected:
                return selected

        inferred: List[str] = []
        if isinstance(target, BaseException):
            inferred.append("runtime")
        elif isinstance(target, Path):
            suffix = target.suffix.lower()
            if suffix == ".py":
                inferred.extend(["code", "security"])
            elif suffix in {".html", ".htm"}:
                inferred.append("ui")
            elif suffix in {".txt", ".toml"}:
                inferred.append("dependency")
        elif isinstance(target, dict):
            key_map = {
                "code": "code",
                "traceback": "runtime",
                "error": "runtime",
                "status_code": "api",
                "url": "api",
                "sql": "database",
                "query": "database",
                "service": "integration",
                "endpoint": "integration",
                "jsonrpc": "mcp",
                "transport": "mcp",
                "agent_id": "agent",
                "max_steps": "agent",
                "steps": "workflow" if isinstance(target.get("steps"), list) else "agent",
                "latency_ms": "performance",
                "memory_mb": "performance",
                "modules": "dependency",
                "requirements": "dependency",
                "html": "ui",
            }
            for k, dom in key_map.items():
                if k in target and dom not in inferred:
                    inferred.append(dom)
            if "code" in target and "security" not in inferred:
                inferred.append("security")
        elif isinstance(target, str):
            lower = target.lower()
            if "traceback" in lower or "error:" in lower:
                inferred.append("runtime")
            if any(k in lower for k in ("select ", "delete ", "update ", "drop table")):
                inferred.append("database")
            if "<html" in lower or "<img" in lower or "<input" in lower:
                inferred.append("ui")
            if any(k in lower for k in ("def ", "import ", "except:", "eval(")):
                inferred.extend(["code", "security"])

        if not inferred:
            inferred = ["code", "runtime", "security"]

        return [self._debuggers[d] for d in inferred if d in self._debuggers]

    def diagnose(
        self,
        target: Any = None,
        problem_description: str = "",
        domains: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Run end-to-end diagnosis, root cause analysis, and recommendation generation."""
        ctx = context or {}
        session_id = f"dbg-{uuid.uuid4().hex[:8]}"
        selected = self.select_debuggers(domains=domains, target=target, context=ctx)

        specialized_results: List[DiagnosticResult] = []
        all_problems: List[Dict[str, Any]] = []
        all_evidence: List[Dict[str, Any]] = []
        reproduction_steps: List[Dict[str, Any]] = []

        for dbg in selected:
            res = dbg.diagnose(target, ctx)
            specialized_results.append(res)
            all_problems.extend(res.problems_detected)
            all_evidence.extend(res.evidence)
            reproduction_steps.append({
                "debugger": dbg.name,
                "domain": dbg.domain,
                **res.reproduction,
            })

        rca: RootCauseReport = self.root_cause_analyzer.analyze(
            problem_description=problem_description or f"Diagnostic run for {session_id}",
            evidence=all_evidence,
            context=ctx,
        )
        for prop in rca.patch_proposals:
            self._proposals[prop.proposal_id] = prop

        statuses = {r.status for r in specialized_results}
        if "CRITICAL" in statuses:
            overall_status = "CRITICAL"
        elif "ISSUE_DETECTED" in statuses or all_problems:
            overall_status = "ISSUE_DETECTED"
        else:
            overall_status = "HEALTHY"

        session = {
            "session_id": session_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "status": overall_status,
            "problem_description": problem_description,
            "domains_run": [dbg.domain for dbg in selected],
            "problems_count": len(all_problems),
            "problems_detected": all_problems,
            "specialized_results": [r.to_dict() for r in specialized_results],
            "reproduction_steps": reproduction_steps,
            "root_cause_report": rca.to_dict(),
            "impact_explanation": rca.impact_explanation,
            "fix_recommendations": rca.fix_recommendations,
            "patch_proposals": [p.to_dict() for p in rca.patch_proposals],
        }
        self._sessions.append(session)
        return session

    def propose_patch(
        self,
        target_file: str,
        original: str,
        updated: str,
        description: str,
        destructive: bool = False,
        environment: str = "development",
        risk_level: str = "low",
    ) -> PatchProposal:
        """Create and register a controlled PatchProposal."""
        proposal = self.root_cause_analyzer.propose_patch(
            target_file=target_file,
            original=original,
            updated=updated,
            description=description,
            destructive=destructive,
            environment=environment,
            risk_level=risk_level,
        )
        self._proposals[proposal.proposal_id] = proposal
        return proposal

    def approve_patch(self, proposal_id: str, approver: str) -> Dict[str, Any]:
        """Approve a registered PatchProposal."""
        prop = self._proposals.get(proposal_id)
        if prop is None:
            return {"approved": False, "status": "NOT_FOUND", "proposal_id": proposal_id}
        prop.approve(approver)
        return {"approved": True, "status": "APPROVED", "proposal": prop.to_dict()}

    def apply_patch(
        self,
        proposal_id: str,
        updated_content: Optional[str] = None,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Apply a registered PatchProposal, enforcing approval gates."""
        prop = self._proposals.get(proposal_id)
        if prop is None:
            return {"applied": False, "status": "NOT_FOUND", "proposal_id": proposal_id}
        return self.root_cause_analyzer.apply_patch(
            proposal=prop,
            updated_content=updated_content,
            workspace_root=self.workspace_root,
            dry_run=dry_run,
        )

    def verify_regression(
        self,
        incident_id: str,
        test_target: Optional[str | Path] = None,
        pre_fix_problems: Optional[List[Dict[str, Any]]] = None,
        post_fix_diagnostic: Optional[Dict[str, Any]] = None,
        run_pytest: bool = False,
        test_result: Optional[TestExecutionResult] = None,
    ) -> VerificationReport:
        """Run regression verification and return a VerificationReport."""
        result = test_result
        if run_pytest and result is None:
            result = self.regression_engine.run_tests(
                test_target=test_target,
                workspace_root=self.workspace_root,
            )
        proposals = [p.to_dict() for p in self._proposals.values()]
        return self.regression_engine.verify_fix(
            incident_id=incident_id,
            pre_fix_problems=pre_fix_problems,
            post_fix_diagnostic=post_fix_diagnostic,
            test_result=result,
            patch_proposals=proposals,
        )

    def list_sessions(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Return recent diagnostic sessions (newest first)."""
        return list(reversed(self._sessions[-limit:]))

    def get_overview(self) -> Dict[str, Any]:
        """Return summary metrics for the Debugger Dashboard."""
        open_issues = sum(s.get("problems_count", 0) for s in self._sessions)
        return {
            "total_components": 15,
            "specialized_debuggers": [dbg.name for dbg in self._debuggers.values()],
            "core_engines": ["MasterDebugger", "RootCauseAnalyzer", "RegressionVerificationEngine"],
            "sessions_count": len(self._sessions),
            "open_issues_count": open_issues,
            "pending_approvals": sum(
                1 for p in self._proposals.values() if p.requires_approval and not p.approved
            ),
            "latest_session": self._sessions[-1] if self._sessions else None,
        }
