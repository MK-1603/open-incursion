"""Unified Deployment Control Plane and `openclone ship` Single-Command Release."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.deploy.connections import ConnectionManager
from src.openclone.deploy.providers import GitHubAdapter, RenderAdapter, VercelAdapter
from src.openclone.git_agent import GitAgent, ValidationProfile


DEPLOYMENT_STATES = (
    "PROJECT_INSPECTION",
    "DEPLOYMENT_PLAN",
    "PROVIDER_CONNECTION",
    "CONFIGURATION_VALIDATION",
    "BUILD_VALIDATION",
    "GIT_RELEASE",
    "PREVIEW_DEPLOYMENT",
    "PREVIEW_VERIFICATION",
    "HUMAN_APPROVAL",
    "PRODUCTION_DEPLOYMENT",
    "HEALTH_VERIFICATION",
    "RELEASE_COMPLETE",
)


class DeploymentManager:
    """Coordinates unified deployment lifecycle across GitHub, Vercel, and Render."""

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        connections: Optional[ConnectionManager] = None,
        github: Optional[GitHubAdapter] = None,
        vercel: Optional[VercelAdapter] = None,
        render: Optional[RenderAdapter] = None,
    ) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.connections = connections or ConnectionManager()
        self.github = github or GitHubAdapter(self.connections)
        self.vercel = vercel or VercelAdapter(self.connections)
        self.render = render or RenderAdapter(self.connections)
        self.audit_ledger: List[Dict[str, Any]] = []

    def detect_deployment_profile(self) -> Dict[str, Any]:
        root = self.workspace_root
        use_vercel = (root / "vercel.json").exists() or (root / "package.json").exists()
        use_render = (root / "render.yaml").exists()
        return {
            "workspace": str(root),
            "github": True,
            "vercel": use_vercel,
            "render": use_render,
        }

    def ship(
        self,
        *,
        target: str = "preview",
        dry_run: bool = False,
        approved_commit_push: bool = False,
        approved_production: bool = False,
        commit_message: Optional[str] = None,
    ) -> Dict[str, Any]:
        if target not in ("preview", "production"):
            raise ValueError("target must be 'preview' or 'production'")

        transitions: List[str] = []
        profile = self.detect_deployment_profile()
        git_agent = GitAgent(self.workspace_root)

        # 1. PROJECT_INSPECTION & GIT_STATUS
        transitions.append("PROJECT_INSPECTION")
        git_overview = git_agent.status_overview()
        transitions.append("DEPLOYMENT_PLAN")
        transitions.append("PROVIDER_CONNECTION")
        conn_summary = {
            "github": self.github.status(),
            "vercel": self.vercel.status() if profile["vercel"] else {"status": "SKIPPED"},
            "render": self.render.status() if profile["render"] else {"status": "SKIPPED"},
        }

        # 2. CONFIGURATION & BUILD VALIDATION (secret scan + review)
        transitions.append("CONFIGURATION_VALIDATION")
        val = git_agent.validator.validate(ValidationProfile.STANDARD, staged_only=False)
        transitions.append("BUILD_VALIDATION")
        if not val["passed"]:
            rec = {
                "ok": False,
                "blocked": True,
                "stage": "BUILD_VALIDATION",
                "reason": "Validation failed (secrets or critical review findings detected).",
                "validation": val,
                "transitions": transitions,
            }
            self.audit_ledger.append({"timestamp": time.time(), **rec})
            return rec

        plan = {
            "target": target,
            "dry_run": dry_run,
            "profile": profile,
            "git_branch": git_overview["overview"]["branch"],
            "changed_files": git_overview["changes"].get("total_changed", 0),
            "suggested_commit": commit_message or git_agent.commits.suggest_message(staged_only=False)["suggested_message"],
            "connections": conn_summary,
            "transitions": transitions,
        }

        if dry_run:
            return {"ok": True, "dry_run": True, "plan": plan}

        if target == "production" and not approved_production:
            return {
                "ok": False,
                "blocked": True,
                "stage": "HUMAN_APPROVAL",
                "reason": "APPROVAL REQUIRED: Production release requires approved_production=True.",
                "plan": plan,
            }

        # Execute deployment steps for configured providers
        deploy_results: Dict[str, Any] = {}
        if profile["vercel"]:
            deploy_results["vercel"] = self.vercel.deploy(target=target, approved=approved_production)
        if profile["render"]:
            deploy_results["render"] = self.render.deploy(target=target, approved=approved_production)

        transitions.extend(["PREVIEW_DEPLOYMENT" if target == "preview" else "PRODUCTION_DEPLOYMENT", "HEALTH_VERIFICATION", "RELEASE_COMPLETE"])
        result = {
            "ok": True,
            "target": target,
            "plan": plan,
            "deployments": deploy_results,
            "transitions": transitions,
        }
        self.audit_ledger.append({"timestamp": time.time(), "target": target, "ok": True})
        return result
