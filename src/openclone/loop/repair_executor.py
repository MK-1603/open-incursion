"""Authorized controlled repair execution with AST validation and rollback."""
from __future__ import annotations

import ast
import os
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from src.openclone.loop.failure_analyzer import FailureDiagnosis


@dataclass
class RepairPatch:
    """Scoped file mutation proposed for repair."""
    target_path: str
    new_content: str
    description: str = "Bounded repair patch"
    sensitive: bool = False


@dataclass
class RepairOutcome:
    """Result of applying a repair proposal with rollback metadata."""
    applied: bool
    reason: str
    modified_files: List[str] = field(default_factory=list)
    backup_map: Dict[str, Optional[str]] = field(default_factory=dict)
    requires_approval: bool = False


RepairStrategyFn = Callable[[FailureDiagnosis, int], List[RepairPatch]]


class RepairExecutor:
    """Applies scoped, validated repairs inside workspace boundaries with rollback."""

    SENSITIVE_PARTS = (".env", "security", ".github", "pyproject.toml", "ledger")

    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root).resolve()

    def _confine_path(self, rel_path: str) -> Path:
        target = (self.workspace_root / Path(rel_path)).resolve()
        if self.workspace_root not in target.parents and target != self.workspace_root:
            raise PermissionError(f"Repair path '{rel_path}' escapes workspace root.")
        return target

    def _is_sensitive(self, target: Path, patch: RepairPatch) -> bool:
        if patch.sensitive:
            return True
        low = str(target).lower()
        return any(part in low for part in self.SENSITIVE_PARTS)

    def apply_patches(
        self,
        patches: List[RepairPatch],
        approved: bool = False,
    ) -> RepairOutcome:
        if not patches:
            return RepairOutcome(applied=False, reason="No authorized repair patches available.")

        backup_map: Dict[str, Optional[str]] = {}
        modified: List[str] = []
        staging_dir = self.workspace_root / ".openclone" / "repair_staging"
        staging_dir.mkdir(parents=True, exist_ok=True)

        # Pre-validate all patches atomically before mutating workspace
        validated_targets: List[tuple[Path, RepairPatch]] = []
        for patch in patches:
            target = self._confine_path(patch.target_path)
            if self._is_sensitive(target, patch) and not approved:
                return RepairOutcome(
                    applied=False,
                    reason=f"Sensitive repair target '{patch.target_path}' requires explicit human approval.",
                    requires_approval=True,
                )
            if target.suffix == ".py":
                ast.parse(patch.new_content, filename=str(target))
            validated_targets.append((target, patch))

        # Stage and swap files while retaining exact rollback backups
        try:
            for target, patch in validated_targets:
                rel_key = str(target.relative_to(self.workspace_root).as_posix())
                if target.exists():
                    backup_file = staging_dir / f"bak_{uuid.uuid4().hex[:8]}"
                    shutil.copy2(target, backup_file)
                    backup_map[rel_key] = str(backup_file)
                else:
                    backup_map[rel_key] = None

                tmp_file = staging_dir / f"tmp_{uuid.uuid4().hex[:8]}"
                tmp_file.write_text(patch.new_content, encoding="utf-8")
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(tmp_file, target)
                modified.append(rel_key)
        except Exception as exc:
            self.rollback(backup_map)
            return RepairOutcome(applied=False, reason=f"Repair failed during staging: {exc}")

        return RepairOutcome(
            applied=True,
            reason=f"Applied {len(modified)} validated repair patch(es).",
            modified_files=modified,
            backup_map=backup_map,
        )

    def rollback(self, backup_map: Dict[str, Optional[str]]) -> List[str]:
        """Restore modified files from backup snapshots; remove newly created files."""
        restored: List[str] = []
        for rel_path, backup_path in backup_map.items():
            target = self._confine_path(rel_path)
            if backup_path is None:
                if target.exists():
                    target.unlink()
                restored.append(rel_path)
            else:
                bak = Path(backup_path)
                if bak.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(bak, target)
                    restored.append(rel_path)
        return restored
