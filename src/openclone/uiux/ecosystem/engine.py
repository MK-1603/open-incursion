"""Centralized UI Intelligence System Orchestrator & Multi-Agent Bridge for OpenClone."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from openclone.uiux.ecosystem.analyzer import UIAnalysisEngine
from openclone.uiux.ecosystem.discovery import UIDiscoveryEngine
from openclone.uiux.ecosystem.integrator import UIIntegrationEngine
from openclone.uiux.ecosystem.library_registry import UILibraryRegistry
from openclone.uiux.ecosystem.models import UIEntryKind, UIIntegrationMethod
from openclone.uiux.ecosystem.preview import UIPreviewEngine


class UIIntelligenceSystem:
    """Unified UI Intelligence facade connecting Registry, Discovery, Analysis, Preview, and Integration."""

    CONNECTED_AGENT_ROLES = {
        "software_architect": {
            "agent_id": "agent-project-intelligence-architect",
            "responsibilities": [
                "Evaluate UI library architecture fit, framework alignment, dependency footprint, and licensing compliance",
            ],
        },
        "uiux_designer": {
            "agent_id": "agent-uiux-auditor",
            "responsibilities": [
                "Audit visual craft (Hallmark/Impeccable), typography, 4px/8px spacing, contrast, and preview comparisons",
            ],
        },
        "frontend_engineer": {
            "agent_id": "agent-frontend-craftsman",
            "responsibilities": [
                "Discover UI components/sections/animations, adapt code & tokens, and execute approved integrations",
            ],
        },
        "qa_engineer": {
            "agent_id": "agent-independent-verifier",
            "responsibilities": [
                "Verify security scan clearance, accessibility, responsiveness, and post-integration build/lint/typecheck gates",
            ],
        },
        "project_orchestrator": {
            "agent_id": "DesignLifecycleOrchestrator",
            "responsibilities": [
                "Coordinate discovery -> evaluation -> preview -> approval-gated integration -> verification end-to-end",
            ],
        },
    }

    def __init__(self):
        self.registry = UILibraryRegistry()
        self.discovery = UIDiscoveryEngine(self.registry)
        self.analyzer = UIAnalysisEngine(self.registry)
        self.preview = UIPreviewEngine(self.registry, self.discovery, self.analyzer)
        self.integrator = UIIntegrationEngine(self.registry, self.discovery, self.analyzer)

    def get_system_overview(self) -> Dict[str, Any]:
        libs = self.registry.list_all()
        return {
            "system": "OpenClone Centralized UI Intelligence System",
            "registered_libraries": len(libs),
            "library_ids": [l.library_id for l in libs],
            "categories": self.discovery.list_categories(),
            "connected_agent_roles": list(self.CONNECTED_AGENT_ROLES.keys()),
        }

    def assist_agent(
        self,
        agent_role: str,
        query: str = "",
        component_id: Optional[str] = None,
        target_framework: str = "react",
        commercial_project: bool = True,
    ) -> Dict[str, Any]:
        """Unified role-aware entry point preventing agents from duplicating external UI integrations."""
        role_key = agent_role.lower().strip()
        if role_key not in self.CONNECTED_AGENT_ROLES:
            raise ValueError(
                f"Unknown UI intelligence agent role '{agent_role}'. Expected one of: {list(self.CONNECTED_AGENT_ROLES.keys())}"
            )

        matches = self.discovery.search(query=query, framework=target_framework, commercial_safe_only=commercial_project)
        target_entry = self.discovery.get(component_id) if component_id else (matches[0] if matches else None)

        response: Dict[str, Any] = {
            "agent_role": role_key,
            "mapped_agent_id": self.CONNECTED_AGENT_ROLES[role_key]["agent_id"],
            "query": query,
            "target_framework": target_framework,
            "discovered_count": len(matches),
            "top_matches": [m.to_dict() for m in matches[:5]],
        }

        if target_entry:
            analysis = self.analyzer.analyze_component(
                target_entry,
                target_framework=target_framework,
                commercial_project=commercial_project,
            )
            if role_key == "software_architect":
                response["architecture_brief"] = {
                    "library": self.registry.get(target_entry.library_id).to_dict(),
                    "dependency_audit": analysis.dependency_audit,
                    "license_audit": analysis.license_audit,
                    "framework_compatibility": analysis.framework_compatibility,
                }
            elif role_key == "uiux_designer":
                response["design_brief"] = self.preview.generate_preview(target_entry.component_id, target_framework)
                response["visual_quality_score"] = round(analysis.visual_quality_score, 1)
                response["grid_compliance_pct"] = round(analysis.grid_compliance_pct, 1)
            elif role_key == "frontend_engineer":
                plan = self.integrator.prepare_integration_plan(
                    component_id=target_entry.component_id,
                    target_framework=target_framework,
                    commercial_project=commercial_project,
                )
                response["integration_plan"] = plan.to_dict()
            elif role_key == "qa_engineer":
                response["qa_gate_report"] = analysis.to_dict()
            elif role_key == "project_orchestrator":
                plan = self.integrator.prepare_integration_plan(
                    component_id=target_entry.component_id,
                    target_framework=target_framework,
                    commercial_project=commercial_project,
                )
                response["orchestration_bundle"] = {
                    "preview": self.preview.generate_preview(target_entry.component_id, target_framework),
                    "analysis": analysis.to_dict(),
                    "integration_plan": plan.to_dict(),
                }

        return response


_default_ui_intelligence: Optional[UIIntelligenceSystem] = None


def get_ui_intelligence_system() -> UIIntelligenceSystem:
    global _default_ui_intelligence
    if _default_ui_intelligence is None:
        _default_ui_intelligence = UIIntelligenceSystem()
    return _default_ui_intelligence
