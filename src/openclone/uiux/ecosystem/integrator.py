"""UI Integration Engine handling verified installation strategies, design adaptation, and approval-gated writes."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from openclone.uiux.impeccable_auditor import ImpeccableAuditor
from openclone.uiux.tokens import ELEVATION_SHADOWS
from openclone.uiux.ecosystem.analyzer import UIAnalysisEngine
from openclone.uiux.ecosystem.discovery import UIDiscoveryEngine
from openclone.uiux.ecosystem.library_registry import UILibraryRegistry
from openclone.uiux.ecosystem.models import (
    UIComponentEntry,
    UIIntegrationMethod,
    UIIntegrationPlan,
)


class UIIntegrationEngine:
    """Safely plans and applies UI component integrations under strict approval, security, and design gates."""

    def __init__(self, registry: UILibraryRegistry, discovery: UIDiscoveryEngine, analyzer: UIAnalysisEngine):
        self.registry = registry
        self.discovery = discovery
        self.analyzer = analyzer
        self.impeccable = ImpeccableAuditor()

    def select_best_verified_method(
        self,
        library_id: str,
        preferred_method: Optional[UIIntegrationMethod] = None,
    ) -> UIIntegrationMethod:
        """Select a verified integration method, refusing unverified API/MCP assumptions."""
        lib = self.registry.get(library_id)
        if not lib:
            raise ValueError(f"Unknown UI library: '{library_id}'")

        if preferred_method is not None:
            if not self.registry.supports_method_verified(library_id, preferred_method):
                raise ValueError(
                    f"Integration method '{preferred_method.value}' is NOT verified for library '{library_id}'. "
                    f"Verified note: {lib.verified_interfaces.verification_notes}"
                )
            return preferred_method

        preference_order = [
            UIIntegrationMethod.OFFICIAL_MCP,
            UIIntegrationMethod.SHADCN_REGISTRY,
            UIIntegrationMethod.NPM_PACKAGE,
            UIIntegrationMethod.CLI_INSTALL,
            UIIntegrationMethod.COMMUNITY_MCP,
            UIIntegrationMethod.DIRECT_SOURCE_IMPORT,
        ]
        for method in preference_order:
            if self.registry.supports_method_verified(library_id, method):
                return method

        return UIIntegrationMethod.DIRECT_SOURCE_IMPORT

    def adapt_to_design_system(
        self,
        entry: UIComponentEntry,
        target_framework: str = "react",
        brand_accent_hex: str = "#FAFAFA",
    ) -> tuple[str, Dict[str, str]]:
        """Adapt imported component markup/styles to target framework and OpenClone's 4px/8px token system."""
        markup = entry.preview_markup.strip()
        styles = entry.preview_styles.strip()

        # Snap off-grid arbitrary pixel tokens using ImpeccableAuditor
        def _snap_px(match: re.Match) -> str:
            px_val = int(match.group(1))
            return f"[{self.impeccable.calibrate_spacing(px_val)}px]"

        markup = re.sub(r"\[(\d+)px\]", _snap_px, markup)
        # Eliminate AI dead left/right gap boxes (`mx-auto max-w-3xl/4xl/5xl`) -> edge-aligned full width
        markup = re.sub(
            r"\b(?:mx-auto\s+max-w-(?:xs|sm|md|lg|xl|2xl|3xl|4xl|5xl)|max-w-(?:xs|sm|md|lg|xl|2xl|3xl|4xl|5xl)\s+mx-auto)\b",
            "w-full",
            markup,
        )

        injected_tokens = {
            "--ui-surface-canvas": "#050506",
            "--ui-surface-card": "#111114",
            "--ui-border-subtle": "#27272A",
            "--ui-accent-primary": brand_accent_hex,
            "--ui-container-width": "100%",
            "--ui-gutter-inline": "clamp(16px, 3vw, 48px)",
            "--ui-elevation-card": ELEVATION_SHADOWS.get("card", "0 1px 2px rgba(0,0,0,0.4)"),
        }

        if target_framework.lower() in ("react", "nextjs"):
            jsx_body = re.sub(r"\bclass=", "className=", markup)
            jsx_body = re.sub(r"\bfor=", "htmlFor=", jsx_body)
            component_symbol = re.sub(r"[^A-Za-z0-9]", "", entry.name.title()) or "AdaptedUIComponent"
            adapted_code = (
                f"// Source: {entry.source_url} ({entry.component_id}) | License: {entry.license_tier}\n"
                f"// Adapted by OpenClone UI Intelligence System\n"
                f"import React from 'react';\n\n"
                f"export function {component_symbol}() {{\n"
                f"  return (\n"
                f"    {jsx_body}\n"
                f"  );\n"
                f"}}\n"
            )
            if styles:
                adapted_code += f"\n/* Component Stylesheet Block:\n{styles}\n*/\n"
        else:
            adapted_code = f"<!-- Source: {entry.source_url} ({entry.component_id}) -->\n{markup}\n"
            if styles:
                adapted_code += f"<style>\n{styles}\n</style>\n"

        return adapted_code, injected_tokens

    def prepare_integration_plan(
        self,
        component_id: str,
        target_framework: str = "react",
        target_file_path: Optional[str] = None,
        preferred_method: Optional[UIIntegrationMethod] = None,
        commercial_project: bool = True,
        brand_accent_hex: str = "#FAFAFA",
    ) -> UIIntegrationPlan:
        """Analyze, adapt, inspect dependencies/licenses, and issue an approval-bound integration plan."""
        entry = self.discovery.get(component_id)
        if not entry:
            raise ValueError(f"Unknown UI component ID: '{component_id}'")
        lib = self.registry.get(entry.library_id)
        if not lib:
            raise ValueError(f"Library '{entry.library_id}' missing from UILibraryRegistry")

        chosen_method = self.select_best_verified_method(entry.library_id, preferred_method)
        report = self.analyzer.analyze_component(
            entry,
            target_framework=target_framework,
            commercial_project=commercial_project,
        )
        adapted_code, tokens = self.adapt_to_design_system(
            entry,
            target_framework=target_framework,
            brand_accent_hex=brand_accent_hex,
        )

        # Re-run static security check on final adapted code
        final_sec = self.analyzer.analyze_code(
            target_id=f"{entry.component_id}-adapted",
            library_id=entry.library_id,
            code=adapted_code,
            supported_frameworks=entry.frameworks,
            dependencies=entry.dependencies,
            license_tier=entry.license_tier,
            target_framework=target_framework,
            commercial_project=commercial_project,
        )

        safe_slug = re.sub(r"[^a-zA-Z0-9_-]", "-", entry.component_id)
        ext = "tsx" if target_framework.lower() in ("react", "nextjs") else "html"
        rel_path = target_file_path or f"src/components/ui/{safe_slug}.{ext}"

        commands_to_review: List[str] = []
        vi = lib.verified_interfaces
        if chosen_method == UIIntegrationMethod.CLI_INSTALL and vi.cli_command_template:
            cmd = vi.cli_command_template.format(component=entry.cli_target or safe_slug, block=entry.cli_target or safe_slug)
            commands_to_review.append(cmd)
        elif chosen_method == UIIntegrationMethod.SHADCN_REGISTRY and entry.registry_url:
            commands_to_review.append(f"npx shadcn@latest add {entry.registry_url}")
        elif chosen_method == UIIntegrationMethod.NPM_PACKAGE and vi.npm_package_name:
            commands_to_review.append(f"npm install {vi.npm_package_name}")
        elif chosen_method == UIIntegrationMethod.OFFICIAL_MCP and vi.mcp_endpoint_or_command:
            commands_to_review.append(f"# Connect verified MCP: {vi.mcp_endpoint_or_command}")
        elif chosen_method == UIIntegrationMethod.COMMUNITY_MCP and vi.community_mcp_command:
            commands_to_review.append(f"# Community MCP (verify repo checksum before enabling): {vi.community_mcp_command}")

        if entry.dependencies and chosen_method == UIIntegrationMethod.DIRECT_SOURCE_IMPORT:
            commands_to_review.append(f"npm install {' '.join(entry.dependencies)}")

        warnings = list(report.license_audit.get("warnings", [])) + list(report.recommendations)
        digest_payload = json.dumps({
            "component_id": entry.component_id,
            "library_id": entry.library_id,
            "method": chosen_method.value,
            "target_file_path": rel_path,
            "packages": entry.dependencies,
            "code_sha256": hashlib.sha256(adapted_code.encode("utf-8")).hexdigest(),
        }, sort_keys=True)
        plan_digest = hashlib.sha256(digest_payload.encode("utf-8")).hexdigest()[:24]

        post_checks = [
            "npm run lint",
            "npx tsc --noEmit",
            "npm run build",
        ]

        return UIIntegrationPlan(
            plan_id=f"ui-plan-{plan_digest[:12]}",
            component_id=entry.component_id,
            library_id=entry.library_id,
            chosen_method=chosen_method,
            target_framework=target_framework,
            target_file_path=rel_path,
            packages_to_install=list(entry.dependencies),
            commands_to_review=commands_to_review,
            adapted_source_code=adapted_code,
            design_tokens_injected=tokens,
            security_cleared=final_sec.security_scan["passed"],
            license_cleared=report.license_audit["cleared_for_app_use"],
            plan_digest=plan_digest,
            post_integration_checks=post_checks,
            requires_approval=True,
            warnings=warnings,
        )

    def execute_integration(
        self,
        plan: UIIntegrationPlan,
        workspace_root: Path,
        approval_digest: str,
        run_verification_checks: bool = False,
    ) -> Dict[str, Any]:
        """Write adapted component into workspace ONLY after cryptographic plan_digest approval and boundary checks."""
        if not approval_digest or approval_digest.strip() != plan.plan_digest:
            raise PermissionError(
                "Integration rejected: valid approval_digest matching plan_digest is required before modifying project files or installing packages."
            )
        if not plan.security_cleared:
            raise PermissionError("Integration blocked: static security scan did not clear component source code.")
        if not plan.license_cleared:
            raise PermissionError("Integration blocked: commercial/license restrictions are not cleared for automated import.")

        ws_resolved = workspace_root.resolve()
        candidate_path = (ws_resolved / plan.target_file_path).resolve()
        if not candidate_path.is_relative_to(ws_resolved):
            raise PermissionError(
                f"Workspace boundary violation: '{plan.target_file_path}' escapes authorized workspace root '{ws_resolved}'."
            )

        candidate_path.parent.mkdir(parents=True, exist_ok=True)
        candidate_path.write_text(plan.adapted_source_code, encoding="utf-8")

        verification_results: List[Dict[str, Any]] = []
        if run_verification_checks:
            verification_results = self._run_project_checks(ws_resolved, plan.post_integration_checks)

        return {
            "status": "INTEGRATED",
            "plan_id": plan.plan_id,
            "approval_digest_verified": True,
            "written_file": str(candidate_path),
            "packages_pending_review": plan.packages_to_install,
            "commands_to_run": plan.commands_to_review,
            "post_integration_checks": plan.post_integration_checks,
            "verification_results": verification_results,
        }

    def _run_project_checks(self, workspace_root: Path, checks: List[str]) -> List[Dict[str, Any]]:
        """Run available build/lint/typecheck scripts defined in package.json without blind execution."""
        pkg_json = workspace_root / "package.json"
        if not pkg_json.is_file():
            return [{"check": c, "status": "SKIPPED_NO_PACKAGE_JSON"} for c in checks]

        try:
            pkg_data = json.loads(pkg_json.read_text(encoding="utf-8"))
        except Exception as exc:
            return [{"check": "package.json", "status": "ERROR", "detail": str(exc)}]

        scripts = pkg_data.get("scripts", {})
        results: List[Dict[str, Any]] = []
        allowed_script_map = {
            "npm run lint": ("lint", ["npm", "run", "lint"]),
            "npm run build": ("build", ["npm", "run", "build"]),
            "npx tsc --noEmit": ("typecheck", ["npx", "tsc", "--noEmit"]),
        }
        for check in checks:
            if check not in allowed_script_map:
                continue
            script_key, argv = allowed_script_map[check]
            if script_key in ("lint", "build") and script_key not in scripts:
                results.append({"check": check, "status": f"SKIPPED_NO_{script_key.upper()}_SCRIPT"})
                continue
            if check == "npx tsc --noEmit" and not (workspace_root / "tsconfig.json").is_file():
                results.append({"check": check, "status": "SKIPPED_NO_TSCONFIG"})
                continue
            try:
                proc = subprocess.run(argv, cwd=str(workspace_root), capture_output=True, text=True, timeout=60)
                results.append({
                    "check": check,
                    "status": "PASSED" if proc.returncode == 0 else "FAILED",
                    "returncode": proc.returncode,
                    "output_excerpt": (proc.stdout + proc.stderr)[:400],
                })
            except Exception as exc:
                results.append({"check": check, "status": "ERROR", "detail": str(exc)})
        return results
