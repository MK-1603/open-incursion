"""Comprehensive Environmental and Platform Doctor for OpenClone."""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.core.resources import validate_bundled_resources
from src.openclone.core.runtime_paths import ensure_user_data_layout
from src.openclone.platform.config.manager import ConfigurationManager
from src.openclone.platform.installation.detector import detect_installation_mode
from src.openclone.platform.runtime.toolchains import ToolchainInspector


@dataclass
class DiagnosticCheck:
    """Individual diagnostic inspection result."""
    category: str
    name: str
    status: str  # PASS, WARNING, ERROR, SKIPPED, NOT_APPLICABLE
    details: str
    remediation: Optional[str] = None
    required: bool = True


class PlatformDoctor:
    """Performs deep environmental, installation, runtime, and platform checks."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.config_mgr = ConfigurationManager()

    def run_all_checks(self) -> List[DiagnosticCheck]:
        """Execute complete diagnostic suite."""
        checks: List[DiagnosticCheck] = []

        # 1. Installation Diagnostics
        inst_info = detect_installation_mode()
        checks.append(DiagnosticCheck(
            category="Installation",
            name="Installation Mode",
            status="PASS",
            details=f"Detected: {inst_info.mode} (Executable: {inst_info.executable_path})",
        ))

        # Check executable accessibility
        if Path(inst_info.executable_path).exists():
            checks.append(DiagnosticCheck(
                category="Installation",
                name="Executable Integrity",
                status="PASS",
                details=f"Binary accessible at {inst_info.executable_path}",
            ))
        else:
            checks.append(DiagnosticCheck(
                category="Installation",
                name="Executable Integrity",
                status="ERROR",
                details="Declared executable path not accessible",
                remediation="Reinstall OpenClone using your package manager.",
            ))

        # 2. Runtime Diagnostics
        py_tool = ToolchainInspector.inspect_python()
        if py_tool.available:
            checks.append(DiagnosticCheck(
                category="Runtime",
                name="Python Runtime",
                status="PASS",
                details=f"Python {py_tool.version} (supported)",
            ))
        else:
            checks.append(DiagnosticCheck(
                category="Runtime",
                name="Python Runtime",
                status="ERROR",
                details=f"Python {py_tool.version} (requires >= 3.10)",
                remediation="Upgrade Python to version 3.10 or newer.",
            ))

        # External Toolchains
        toolchains = ToolchainInspector.inspect_all()
        for t_key, t_stat in toolchains.items():
            if t_key == "python":
                continue
            if t_stat.available:
                checks.append(DiagnosticCheck(
                    category="Runtime",
                    name=f"Toolchain: {t_stat.name}",
                    status="PASS",
                    details=f"Found: {t_stat.path} ({t_stat.version or 'ok'})",
                ))
            elif t_stat.required:
                checks.append(DiagnosticCheck(
                    category="Runtime",
                    name=f"Toolchain: {t_stat.name}",
                    status="ERROR",
                    details=t_stat.error_message or "Required toolchain missing",
                    remediation=f"Install '{t_stat.name}' and ensure it is on your system PATH.",
                ))
            else:
                checks.append(DiagnosticCheck(
                    category="Runtime",
                    name=f"Toolchain: {t_stat.name}",
                    status="WARNING",
                    details="Optional toolchain not found",
                    remediation=f"Optional: Install '{t_stat.name}' for enhanced capabilities.",
                    required=False,
                ))

        # 3. Environment & Configuration Diagnostics
        try:
            cfg = self.config_mgr.load_config()
            checks.append(DiagnosticCheck(
                category="Environment",
                name="User Configuration",
                status="PASS",
                details=f"Config path: {self.config_mgr.config_path} (Channel: {cfg.update.channel})",
            ))
        except Exception as e:
            checks.append(DiagnosticCheck(
                category="Environment",
                name="User Configuration",
                status="WARNING",
                details=f"Configuration read error: {e}",
                remediation="Run 'openclone config migrate' to reset or repair configuration.",
            ))

        # Workspace write access
        is_writeable = os.access(self.workspace_root, os.W_OK)
        checks.append(DiagnosticCheck(
            category="Environment",
            name="Workspace Write Access",
            status="PASS" if is_writeable else "ERROR",
            details=str(self.workspace_root),
            remediation=None if is_writeable else "Grant write permissions to workspace directory.",
        ))

        # 4. Platform Core Assets (Central Resource Resolver)
        res_info = validate_bundled_resources()
        if res_info["contracts_dir"] and not res_info["missing_contracts"]:
            checks.append(DiagnosticCheck(
                category="Platform",
                name="Worker Contracts",
                status="PASS",
                details=f"Verified in {res_info['contracts_dir']}",
            ))
        else:
            checks.append(DiagnosticCheck(
                category="Platform",
                name="Worker Contracts",
                status="ERROR",
                details=f"Missing contracts: {res_info['missing_contracts']}",
                remediation="Run 'openclone install repair' or reinstall package.",
            ))

        if res_info["workers_dir"] and res_info["worker_count"] >= 70:
            checks.append(DiagnosticCheck(
                category="Platform",
                name="Worker Registry",
                status="PASS",
                details=f"{res_info['worker_count']} worker definitions verified",
            ))
        else:
            checks.append(DiagnosticCheck(
                category="Platform",
                name="Worker Registry",
                status="ERROR",
                details=f"Worker registry incomplete ({res_info['worker_count']} workers)",
                remediation="Run 'openclone install repair' or reinstall package.",
            ))

        if res_info["templates_dir"] and not res_info["missing_templates"]:
            checks.append(DiagnosticCheck(
                category="Platform",
                name="Project Templates",
                status="PASS",
                details=f"{res_info['template_count']} templates verified in {res_info['templates_dir']}",
            ))
        else:
            checks.append(DiagnosticCheck(
                category="Platform",
                name="Project Templates",
                status="ERROR",
                details=f"Missing templates: {res_info['missing_templates']}",
                remediation="Run 'openclone install repair' or reinstall package.",
            ))

        return checks

    def apply_safe_fixes(self) -> List[str]:
        """Perform explicit, non-destructive repairs (create user data dirs without overwriting secrets)."""
        actions: List[str] = []
        dirs = ensure_user_data_layout()
        actions.append(f"Verified user data layout ({len(dirs)} directories)")
        try:
            self.config_mgr.load_config()
            actions.append(f"Verified user configuration at {self.config_mgr.config_path}")
        except Exception as exc:
            actions.append(f"Configuration check skipped: {exc}")
        return actions

    def render_report(self, json_output: bool = False, verbose: bool = False, fix: bool = False) -> int:
        """Render diagnostic report to stdout with exit code."""
        fix_actions = self.apply_safe_fixes() if fix else []
        checks = self.run_all_checks()
        total_pass = sum(1 for c in checks if c.status == "PASS")
        req_count = sum(1 for c in checks if c.required)
        opt_count = sum(1 for c in checks if not c.required)
        failed_count = sum(1 for c in checks if c.status == "ERROR")

        if json_output:
            data = {
                "summary": {
                    "passed_checks": total_pass,
                    "required_checks": req_count,
                    "optional_checks": opt_count,
                    "failed_checks": failed_count,
                    "total_checks": len(checks),
                },
                "fixes_applied": fix_actions,
                "checks": [
                    {
                        "category": c.category,
                        "name": c.name,
                        "status": c.status,
                        "required": c.required,
                        "details": c.details,
                        "remediation": c.remediation,
                    }
                    for c in checks
                ],
            }
            print(json.dumps(data, indent=2))
            return 0 if failed_count == 0 else 1

        print("=== OpenClone Environmental & Platform Doctor ===")
        if fix_actions:
            for act in fix_actions:
                print(f"  [  FIX  ] {act}")
        for c in checks:
            if not verbose and not c.required and c.status == "PASS":
                continue
            badge = f"[{c.status:^7}]"
            print(f"  {badge} {c.category:13} : {c.name:24} -> {c.details}")
            if c.remediation:
                print(f"            Tip: {c.remediation}")

        print(f"\nPassed checks: {total_pass} | Required checks: {req_count} | Optional checks: {opt_count} | Failed checks: {failed_count}")

        # High-level category summary
        inst_ok = "PASS" if all(c.status != "ERROR" for c in checks if c.category == "Installation") else "FAIL"
        rt_ok = "PASS" if all(c.status != "ERROR" for c in checks if c.category == "Runtime") else "FAIL"
        pkg_ok = "PASS" if all(c.status != "ERROR" for c in checks if c.category == "Platform") else "FAIL"
        cfg_ok = "PASS" if all(c.status != "ERROR" for c in checks if c.category == "Environment") else "FAIL"
        cli_ok = "PASS" if all(c.status != "ERROR" for c in checks if "Executable" in c.name) else "FAIL"

        print("\nDiagnostic Summary:")
        print(f"  Installation     : {inst_ok}")
        print(f"  Runtime          : {rt_ok}")
        print(f"  Package Integrity: {pkg_ok}")
        print(f"  Configuration    : {cfg_ok}")
        print(f"  CLI              : {cli_ok}\n")

        if failed_count > 0:
            print("Status: Issues detected. Follow recommendations above.")
            return 1
        print("Status: All critical systems healthy.")
        return 0
