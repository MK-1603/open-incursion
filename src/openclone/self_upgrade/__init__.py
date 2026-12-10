"""OpenClone Self-Upgrade Engine package."""
from src.openclone.self_upgrade.approval import UpgradeApprovalGate
from src.openclone.self_upgrade.discovery import UpgradeDiscovery, UpgradeOpportunity
from src.openclone.self_upgrade.engine import SelfUpgradeEngine
from src.openclone.self_upgrade.executor import UpgradeExecutionResult, UpgradeExecutor, UpgradePatch
from src.openclone.self_upgrade.planner import UpgradePlan, UpgradePlanner
from src.openclone.self_upgrade.rollback import UpgradeRollback
from src.openclone.self_upgrade.validator import UpgradeValidationResult, UpgradeValidator
from src.openclone.self_upgrade.versioning import VersionManager

__all__ = [
    "SelfUpgradeEngine",
    "UpgradeApprovalGate",
    "UpgradeDiscovery",
    "UpgradeExecutionResult",
    "UpgradeExecutor",
    "UpgradeOpportunity",
    "UpgradePatch",
    "UpgradePlan",
    "UpgradePlanner",
    "UpgradeRollback",
    "UpgradeValidationResult",
    "UpgradeValidator",
    "VersionManager",
]
