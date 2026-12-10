"""Harness policy enforcement unifying ExecutionModePolicy and security scopes."""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set

from src.openclone.autonomous.models import ExecutionMode
from src.openclone.autonomous.policies import ExecutionModePolicy, get_mode_policy
from src.openclone.core.errors import ErrorCode, OpenCloneHarnessError
from src.openclone.harness.security import HarnessSecurityPolicy


class PermissionType(str, enum.Enum):
    """Granular permission categories enforced by HarnessPolicyEnforcer."""
    READ = "READ"
    WRITE = "WRITE"
    EXECUTE = "EXECUTE"
    NETWORK = "NETWORK"
    INSTALL = "INSTALL"
    DEPLOY = "DEPLOY"
    ADMIN = "ADMIN"


@dataclass
class HarnessPolicyConfig:
    """Combined execution, filesystem, command, network, and approval policies."""
    mode: ExecutionMode = ExecutionMode.STANDARD
    allow_network: bool = False
    allow_writes: bool = True
    allowed_permissions: Set[PermissionType] = field(
        default_factory=lambda: {PermissionType.READ, PermissionType.WRITE, PermissionType.EXECUTE}
    )
    allowed_commands: List[str] = field(default_factory=lambda: ["python", "python3", "pytest", "npm", "npx", "node", "git", "py"])
    sensitive_actions: List[str] = field(default_factory=lambda: ["deploy", "delete", "migrate", "push", "external_network", "install", "admin"])


class HarnessPolicyEnforcer:
    """Single policy gateway checking execution permissions prior to action execution."""

    def __init__(self, workspace_root: Path, config: HarnessPolicyConfig | None = None):
        self.config = config or HarnessPolicyConfig()
        self.mode_policy: ExecutionModePolicy = get_mode_policy(self.config.mode)
        self.security = HarnessSecurityPolicy(
            workspace_root=workspace_root,
            allowed_commands=self.config.allowed_commands,
            allow_network=self.config.allow_network,
        )

    def authorize_action(
        self,
        action: str,
        risk_level: str = "LOW",
        approved: bool = False,
        permission: Optional[PermissionType] = None,
    ) -> Dict[str, object]:
        """Determine whether action may proceed or must halt for human approval."""
        normalized_risk = risk_level.upper()
        perm = permission
        if perm is None:
            act_l = action.lower()
            if act_l in ("read", "inspect"):
                perm = PermissionType.READ
            elif act_l in ("write", "edit", "repair"):
                perm = PermissionType.WRITE
            elif act_l in ("network", "external_network", "fetch"):
                perm = PermissionType.NETWORK
            elif act_l in ("install", "pip"):
                perm = PermissionType.INSTALL
            elif act_l in ("deploy", "release"):
                perm = PermissionType.DEPLOY
            elif act_l in ("admin", "policy_change"):
                perm = PermissionType.ADMIN
            else:
                perm = PermissionType.EXECUTE

        if perm == PermissionType.NETWORK and not self.config.allow_network and not approved:
            return {"authorized": False, "requires_approval": True, "permission": perm.value, "reason": "Network permission is disabled by harness policy."}
        if perm in (PermissionType.INSTALL, PermissionType.DEPLOY, PermissionType.ADMIN) and not approved:
            return {"authorized": False, "requires_approval": True, "permission": perm.value, "reason": f"Permission '{perm.value}' requires explicit human approval."}
        if perm not in self.config.allowed_permissions and not approved:
            return {"authorized": False, "requires_approval": True, "permission": perm.value, "reason": f"Permission '{perm.value}' is not in allowed_permissions."}

        needs_approval = (
            normalized_risk in self.mode_policy.require_human_approval_for
            or action.lower() in self.config.sensitive_actions
        )
        if action.lower() == "write" and not self.config.allow_writes:
            raise OpenCloneHarnessError(
                "Workspace write operations disabled by harness read-only policy.",
                code=ErrorCode.ERR_HARNESS_POLICY.value,
            )
        if needs_approval and not approved:
            return {"authorized": False, "requires_approval": True, "permission": perm.value, "reason": f"Action '{action}' ({normalized_risk}) requires explicit human approval."}
        return {"authorized": True, "requires_approval": False, "permission": perm.value, "reason": "Authorized by harness policy."}
