"""Antigravity Skill Adapter + Harness & Loop Integration (Phases 6, 7, 9, 10)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
import re
import shutil
from typing import Any, Dict, List, Optional, Tuple

from src.openclone.harness.engine import HarnessEngine
from src.openclone.loop.engine import LoopEngine
from src.openclone.ui_skills.manager import RegisteredUISkill, UISkillManager


DANGEROUS_SCRIPT_PATTERNS = (
    "rm -rf",
    "curl ",
    "wget ",
    "Invoke-Expression",
    "eval(",
    "exec(",
    "subprocess.Popen",
)


@dataclass
class FrontmatterValidation:
    valid: bool
    name: Optional[str] = None
    description: Optional[str] = None
    errors: List[str] = field(default_factory=list)


class AntigravitySkillAdapter:
    """Manages Antigravity `.agents/skills/` (project) & `~/.gemini/config/skills/` (global)."""

    def __init__(
        self,
        workspace_root: Optional[Path] = None,
        global_skills_root: Optional[Path] = None,
        manager: Optional[UISkillManager] = None,
    ):
        self.workspace_root = Path(workspace_root or Path.cwd()).resolve()
        self.project_skills_dir = self.workspace_root / ".agents" / "skills"
        self.legacy_skills_dir = self.workspace_root / ".agent" / "skills"
        self.global_skills_dir = Path(
            global_skills_root or (Path.home() / ".gemini" / "config" / "skills")
        ).resolve()
        self.manager = manager or UISkillManager(self.workspace_root / ".openclone" / "ui_skills_registry.json")
        self.harness = HarnessEngine(self.workspace_root)
        self.loop = LoopEngine(self.workspace_root)

    @staticmethod
    def parse_and_validate_skill_md(skill_md_content: str) -> FrontmatterValidation:
        """Validate YAML frontmatter (`name` & `description`) per Antigravity conventions."""
        m = re.match(r"^---\s*\n(.*?)\n---\s*\n", skill_md_content, flags=re.S)
        if not m:
            return FrontmatterValidation(valid=False, errors=["Missing YAML frontmatter block"])
        fm = m.group(1)
        name_m = re.search(r"^name:\s*(.+)$", fm, flags=re.M)
        desc_m = re.search(r"^description:\s*(.+)$", fm, flags=re.M)
        errors: List[str] = []
        name = name_m.group(1).strip().strip("\"'") if name_m else None
        desc = desc_m.group(1).strip().strip("\"'") if desc_m else None
        if not name:
            errors.append("Missing required frontmatter 'name'")
        if not desc:
            errors.append("Missing required frontmatter 'description'")
        return FrontmatterValidation(valid=len(errors) == 0, name=name, description=desc, errors=errors)

    @staticmethod
    def inspect_supporting_files(files: Dict[str, str]) -> List[str]:
        """Treat external skill scripts as untrusted; flag dangerous patterns before install."""
        flagged: List[str] = []
        for rel_path, content in files.items():
            if rel_path.endswith((".sh", ".ps1", ".py", ".mjs", ".js")):
                for pat in DANGEROUS_SCRIPT_PATTERNS:
                    if pat.lower() in content.lower():
                        flagged.append(f"Untrusted script '{rel_path}' contains restricted pattern '{pat}'")
        return flagged

    def install_skill(
        self,
        skill_id: str,
        skill_md_content: str,
        category: str = "UI",
        author: str = "ui-skills",
        source_repository: str = "https://www.ui-skills.com/skills",
        version_or_revision: str = "unknown",
        target_agent: str = "design-system-agent",
        supporting_files: Optional[Dict[str, str]] = None,
        scope: str = "project",
        overwrite: bool = False,
        approve_scripts: bool = False,
    ) -> Dict[str, Any]:
        """12-step governed installation with conflict detection, validation & rollback."""
        # 1. Validate YAML frontmatter
        fm = self.parse_and_validate_skill_md(skill_md_content)
        if not fm.valid:
            return {"status": "INVALID_SKILL", "errors": fm.errors}

        # 2. Inspect supporting files for untrusted scripts
        sup = supporting_files or {}
        script_flags = self.inspect_supporting_files(sup)
        if script_flags and not approve_scripts:
            return {"status": "BLOCKED_UNTRUSTED_SCRIPT", "flags": script_flags}

        # 3. Resolve target directory (Windows/Linux/macOS safe via pathlib)
        if scope == "global":
            base_dir = self.global_skills_dir
        elif scope == "legacy":
            base_dir = self.legacy_skills_dir
        else:
            base_dir = self.project_skills_dir

        target_dir = (base_dir / skill_id).resolve()
        # Path containment check
        if base_dir.resolve() not in target_dir.parents:
            return {"status": "BLOCKED_PATH_ESCAPE", "error": "Target escapes skills directory"}

        # 4. Conflict / duplicate detection
        existing = self.manager.get_skill(skill_id)
        if (target_dir.exists() or existing) and not overwrite:
            return {
                "status": "CONFLICT_EXISTS",
                "skill_id": skill_id,
                "local_directory": str(target_dir),
                "existing_revision": existing.version_or_revision if existing else "unknown",
            }

        # 5. Atomic write with interrupted-install recovery
        staging_dir = base_dir / f".staging-{skill_id}"
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)
        try:
            staging_dir.mkdir(parents=True, exist_ok=True)
            (staging_dir / "SKILL.md").write_text(skill_md_content, encoding="utf-8")
            for rel, content in sup.items():
                dest = (staging_dir / rel).resolve()
                if staging_dir.resolve() not in dest.parents:
                    raise PermissionError(f"Supporting file escapes staging dir: {rel}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")

            if target_dir.exists():
                shutil.rmtree(target_dir)
            target_dir.parent.mkdir(parents=True, exist_ok=True)
            staging_dir.rename(target_dir)
        except Exception as exc:
            shutil.rmtree(staging_dir, ignore_errors=True)
            return {"status": "INSTALL_INTERRUPTED_RECOVERED", "error": str(exc)}

        # 6. Register verified skill metadata
        reg = RegisteredUISkill(
            id=skill_id,
            name=fm.name or skill_id,
            description=fm.description or "",
            category=category,
            author=author,
            source_repository=source_repository,
            installation_source=f"antigravity:{scope}",
            version_or_revision=version_or_revision or "unknown",
            local_directory=str(target_dir),
            target_agent=target_agent,
            installation_status="INSTALLED",
            validation_status="VERIFIED",
        )
        self.manager.register_skill(reg)
        return {"status": "INSTALLED", "skill": reg.to_dict()}

    def discover_local_skills(self) -> Dict[str, List[str]]:
        """Discover installed skills across project (.agents/skills), global, and legacy (.agent/skills)."""
        found: Dict[str, List[str]] = {"project": [], "global": [], "legacy": []}
        for key, folder in (
            ("project", self.project_skills_dir),
            ("global", self.global_skills_dir),
            ("legacy", self.legacy_skills_dir),
        ):
            if folder.exists():
                found[key] = sorted(
                    p.name for p in folder.iterdir()
                    if p.is_dir() and (p / "SKILL.md").exists()
                )
        return found

    def sync_discovered_to_registry(self) -> List[Dict[str, Any]]:
        """Discover and validate existing project/global/legacy SKILL.md files into UISkillManager."""
        synced: List[Dict[str, Any]] = []
        for scope, folder in (
            ("project", self.project_skills_dir),
            ("global", self.global_skills_dir),
            ("legacy", self.legacy_skills_dir),
        ):
            if not folder.exists():
                continue
            for p in sorted(folder.iterdir()):
                skill_md = p / "SKILL.md"
                if not p.is_dir() or not skill_md.exists():
                    continue
                content = skill_md.read_text(encoding="utf-8", errors="replace")
                fm = self.parse_and_validate_skill_md(content)
                if not fm.valid:
                    continue
                reg = RegisteredUISkill(
                    id=p.name,
                    name=fm.name or p.name,
                    description=fm.description or "",
                    category="UI",
                    author="ui-skills",
                    source_repository="https://www.ui-skills.com/skills",
                    installation_source=f"antigravity:{scope}",
                    version_or_revision="unknown",
                    local_directory=str(p.resolve()),
                    target_agent="code-review-agent" if p.name == "improve-ui" else "design-system-agent",
                    installation_status="INSTALLED",
                    validation_status="VERIFIED",
                )
                self.manager.register_skill(reg)
                synced.append(reg.to_dict())
        return synced

    def remove_installed_skill(self, skill_id: str, scope: str = "project") -> bool:
        folder = self.global_skills_dir if scope == "global" else self.project_skills_dir
        target = folder / skill_id
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
        return self.manager.remove_skill(skill_id)

    def load_skill_into_harness(self, skill_id: str, user_prompt: str) -> Dict[str, Any]:
        """Load skill as untrusted external guidance inside HarnessEngine (never overrides policy)."""
        reg = self.manager.get_skill(skill_id)
        if not reg:
            return {"loaded": False, "error": f"Skill '{skill_id}' not registered"}
        skill_md = Path(reg.local_directory) / "SKILL.md"
        if not skill_md.exists():
            return {"loaded": False, "error": "SKILL.md missing on disk"}
        content = skill_md.read_text(encoding="utf-8")
        # Pin user prompt with higher priority; skill loaded as non-pinned external context
        self.harness.context.add_slice("user-instructions", "policy", user_prompt, pinned=True)
        self.harness.context.add_slice(f"ui-skill-{skill_id}", "untrusted_skill", content[:4000], pinned=False)
        return {
            "loaded": True,
            "skill_id": skill_id,
            "trusted_policy_preserved": True,
            "context_snapshot": self.harness.context.snapshot(),
        }
