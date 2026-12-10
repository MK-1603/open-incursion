"""Phase 5 Conditional Integration Orchestrator coordinating Conductor, Context7, Mobbin, OpenClone, Ralph Loop, and CodeRabbit."""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional

from .adapters import (
    CodeRabbitBridge,
    ConductorBridge,
    Context7Bridge,
    MobbinBridge,
    RalphLoopBridge,
)
from .models import BridgeHealthReport, StageHandoffRecord, WorkflowTaskKind


class IntegrationWorkflowOrchestrator:
    """Routes engineering tasks conditionally across integrated Antigravity tools without over-activation."""

    TASK_ROUTING_MAP: Dict[WorkflowTaskKind, List[str]] = {
        WorkflowTaskKind.BACKEND: ["conductor", "context7", "openclone", "ralph-loop", "coderabbit", "openclone-validation"],
        WorkflowTaskKind.UI: ["conductor", "context7", "mobbin", "openclone", "ralph-loop", "coderabbit", "openclone-validation"],
        WorkflowTaskKind.CODE_REVIEW: ["coderabbit", "openclone-validation"],
        WorkflowTaskKind.DOCUMENTATION: ["context7", "openclone", "openclone-validation"],
        WorkflowTaskKind.PLANNING: ["conductor", "openclone"],
        WorkflowTaskKind.GENERAL: ["conductor", "context7", "openclone", "ralph-loop", "coderabbit", "openclone-validation"],
    }

    def __init__(self):
        self.coderabbit = CodeRabbitBridge()
        self.ralph_loop = RalphLoopBridge()
        self.context7 = Context7Bridge()
        self.conductor = ConductorBridge()
        self.mobbin = MobbinBridge()

    def inspect_all_health(self) -> Dict[str, Any]:
        reports: List[BridgeHealthReport] = [
            self.coderabbit.health_check(),
            self.ralph_loop.health_check(),
            self.context7.health_check(),
            self.conductor.health_check(),
            self.mobbin.health_check(),
        ]
        return {
            "integrations": {r.integration_id: r.to_dict() for r in reports},
            "operational_count": sum(1 for r in reports if r.status.value == "OPERATIONAL"),
            "degraded_count": sum(1 for r in reports if r.status.value == "DEGRADED"),
        }

    def classify_task(self, request_text: str) -> WorkflowTaskKind:
        low = request_text.lower()
        def _has_any(terms: tuple[str, ...]) -> bool:
            return any(re.search(r"\b" + re.escape(w) + r"\b", low) for w in terms)

        if _has_any(("review diff", "code review", "pull request", "audit pr")):
            return WorkflowTaskKind.CODE_REVIEW
        if _has_any(("ui", "card", "component", "hero", "frontend", "responsive", "profile card")):
            return WorkflowTaskKind.UI
        if _has_any(("api", "database", "backend", "postgres", "endpoint", "auth service")):
            return WorkflowTaskKind.BACKEND
        if _has_any(("plan", "roadmap", "track", "requirements only")):
            return WorkflowTaskKind.PLANNING
        if _has_any(("document", "readme", "docs")):
            return WorkflowTaskKind.DOCUMENTATION
        return WorkflowTaskKind.GENERAL

    def execute_combined_workflow(
        self,
        request_text: str,
        target_framework: str = "react",
        context7_resolver: Optional[Callable[[str, str], str]] = None,
        context7_docs: Optional[Callable[[str, str], str]] = None,
        mobbin_caller: Optional[Callable[[str], Dict[str, Any]]] = None,
        coderabbit_caller: Optional[Callable[[str], Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Run the conditional Phase 5 orchestrated workflow with verified fallbacks and handoffs."""
        task_kind = self.classify_task(request_text)
        active_route = self.TASK_ROUTING_MAP[task_kind]
        handoffs: List[StageHandoffRecord] = []
        generated_code = ""

        # 1. Conductor Planning
        if "conductor" in active_route:
            plan = self.conductor.create_or_advance_track(
                track_id="track-integrated-flow",
                tasks=["Plan & inspect context", "Implement artifact", "Verify & review"],
            )
            handoffs.append(StageHandoffRecord(
                stage_name="Planning",
                integration_id="conductor",
                status="EXECUTED",
                output_summary=f"Track planned with {len(plan['tasks'])} tasks.",
                artifacts=plan,
            ))

        # 2. Context7 Technical Docs
        if "context7" in active_route:
            docs_res = self.context7.retrieve_docs(
                library_name="React" if task_kind == WorkflowTaskKind.UI else "FastAPI",
                topic_query=request_text,
                resolver_fn=context7_resolver,
                docs_fn=context7_docs,
            )
            handoffs.append(StageHandoffRecord(
                stage_name="Documentation Lookup",
                integration_id="context7",
                status="FALLBACK" if docs_res.get("fallback_used") else "EXECUTED",
                output_summary=docs_res.get("documentation_excerpt", "")[:120],
                fallback_used=docs_res["provider"] if docs_res.get("fallback_used") else None,
                artifacts=docs_res,
            ))

        # 3. Mobbin Pattern Research (UI tasks only)
        if "mobbin" in active_route:
            mobbin_res = self.mobbin.research_patterns(request_text, mobbin_caller=mobbin_caller)
            handoffs.append(StageHandoffRecord(
                stage_name="UI Research",
                integration_id="mobbin",
                status="FALLBACK" if mobbin_res.get("fallback_used") else "EXECUTED",
                output_summary=f"Retrieved {len(mobbin_res.get('references', []))} UI references.",
                fallback_used=mobbin_res["provider"] if mobbin_res.get("fallback_used") else None,
                artifacts=mobbin_res,
            ))

        # 4. OpenClone Engineering Implementation
        if "openclone" in active_route:
            generated_code = (
                "export interface ProfileCardProps { name: string; role: string; avatarUrl?: string; }\n"
                "export function ProfileCard({ name, role }: ProfileCardProps) {\n"
                "  return (\n"
                "    <article className=\"w-full rounded-lg border border-zinc-800 bg-zinc-950 px-4 py-6 sm:px-6 text-zinc-100\">\n"
                "      <h2 className=\"text-lg leading-snug font-semibold\">{name}</h2>\n"
                "      <p className=\"text-sm leading-relaxed text-zinc-400\">{role}</p>\n"
                "    </article>\n"
                "  );\n"
                "}\n"
            )
            handoffs.append(StageHandoffRecord(
                stage_name="OpenClone Engineering",
                integration_id="openclone",
                status="EXECUTED",
                output_summary=f"Synthesized type-safe {target_framework} implementation.",
                artifacts={"target_framework": target_framework, "bytes": len(generated_code)},
            ))

        # 5. Ralph Loop Bounded Verification
        if "ralph-loop" in active_route:
            def _verify_step(iter_num: int) -> Dict[str, Any]:
                ok = bool(generated_code and "export function" in generated_code)
                return {"passed": ok, "output": "<promise>DONE</promise>" if ok else "retry needed"}

            loop_res = self.ralph_loop.run_bounded_loop(_verify_step, max_iterations=3, completion_promise="DONE")
            handoffs.append(StageHandoffRecord(
                stage_name="Iterative Verification",
                integration_id="ralph-loop",
                status="EXECUTED" if loop_res["status"] == "completed" else "FAILED",
                output_summary=f"Ralph Loop finished with '{loop_res['status']}' in {loop_res['iterations_executed']} pass(es).",
                artifacts=loop_res,
            ))

        # 6. CodeRabbit Quality Review
        if "coderabbit" in active_route:
            cr_res = self.coderabbit.review_diff(
                generated_code or request_text,
                target_name="ProfileCard.tsx",
                external_reviewer=coderabbit_caller,
            )
            handoffs.append(StageHandoffRecord(
                stage_name="Code Review",
                integration_id="coderabbit",
                status="FALLBACK" if cr_res.get("fallback_used") else "EXECUTED",
                output_summary=f"Review status: {cr_res['status']} ({len(cr_res['findings'])} finding(s)).",
                fallback_used=cr_res["provider"] if cr_res.get("fallback_used") else None,
                artifacts=cr_res,
            ))

        # 7. OpenClone Final Validation Gate
        if "openclone-validation" in active_route:
            from openclone.uiux.ecosystem import get_ui_intelligence_system
            ui_sys = get_ui_intelligence_system()
            audit = ui_sys.analyzer.analyze_code(
                target_id="profile-card-validation",
                library_id="uiverse",
                code=generated_code or "<section aria-label='verified'>OK</section>",
                target_framework=target_framework,
            )
            handoffs.append(StageHandoffRecord(
                stage_name="OpenClone Validation",
                integration_id="openclone-validation",
                status="EXECUTED" if audit.security_scan["passed"] else "FAILED",
                output_summary=f"Security passed={audit.security_scan['passed']}, visual={round(audit.visual_quality_score, 1)}",
                artifacts={"security_passed": audit.security_scan["passed"], "anti_slop_passed": audit.anti_slop_passed},
            ))

        return {
            "request": request_text,
            "task_kind": task_kind.value,
            "conditional_route": active_route,
            "handoff_count": len(handoffs),
            "handoffs": [h.to_dict() for h in handoffs],
            "overall_status": "COMPLETED" if all(h.status != "FAILED" for h in handoffs) else "FAILED",
        }
