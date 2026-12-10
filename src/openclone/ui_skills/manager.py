"""UI Skills Management Engine, 17 Categories & Curated Collection (Phases 2, 3, 4)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
import json
from pathlib import Path
from typing import Any, Dict, List, Optional


CANONICAL_CATEGORIES: List[str] = [
    "Accessibility",
    "Architecture",
    "Code Quality",
    "Color",
    "Debugging",
    "Frontend",
    "Frontend Frameworks",
    "Interaction",
    "Motion",
    "Performance",
    "Design Systems",
    "Testing",
    "Tooling",
    "Typography",
    "UI",
    "Video",
    "3D",
]


# Curated collection (A-O) prioritizing the 5 core ui-skills without installing all 890
CURATED_UI_SKILLS: List[Dict[str, Any]] = [
    {
        "id": "ui-skills-root",
        "name": "UI Skills Root",
        "domain": "O. Design Quality Assurance",
        "category": "UI",
        "priority": 1,
        "target_agent": "design-system-agent",
        "install_cmd": "npx ui-skills add ui-skills-root",
        "source_repository": "https://www.ui-skills.com/skills",
    },
    {
        "id": "frontend-design",
        "name": "Frontend Design",
        "domain": "D. Frontend Development",
        "category": "Frontend",
        "priority": 2,
        "target_agent": "ui-designer-agent",
        "install_cmd": "npx ui-skills add frontend-design",
        "source_repository": "https://www.ui-skills.com/skills",
    },
    {
        "id": "improve-ui",
        "name": "Improve UI",
        "domain": "O. Design Quality Assurance",
        "category": "Code Quality",
        "priority": 3,
        "target_agent": "code-review-agent",
        "install_cmd": "npx ui-skills add improve-ui",
        "source_repository": "https://www.ui-skills.com/skills",
    },
    {
        "id": "improve-react",
        "name": "Improve React",
        "domain": "E. React and Next.js",
        "category": "Frontend Frameworks",
        "priority": 4,
        "target_agent": "frontend-developer-agent",
        "install_cmd": "npx ui-skills add improve-react",
        "source_repository": "https://www.ui-skills.com/skills",
    },
    {
        "id": "improve-animations",
        "name": "Improve Animations",
        "domain": "I. Animation Engineering",
        "category": "Motion",
        "priority": 5,
        "target_agent": "creative-agent",
        "install_cmd": "npx ui-skills add improve-animations",
        "source_repository": "https://www.ui-skills.com/skills",
    },
]


@dataclass
class RegisteredUISkill:
    id: str
    name: str
    description: str
    category: str
    author: str
    source_repository: str
    installation_source: str
    version_or_revision: str  # verified upstream value or "unknown"
    local_directory: str
    target_agent: str
    compatibility: List[str] = field(default_factory=lambda: ["antigravity", "openclone"])
    dependencies: List[str] = field(default_factory=list)
    installation_status: str = "REGISTERED"  # REGISTERED, INSTALLED, INTERRUPTED, REMOVED
    validation_status: str = "UNVERIFIED"    # VERIFIED, INVALID, UNVERIFIED
    custom_categories: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class UISkillManager:
    """Manages UI Skills discovery, registration, search, validation, updates & removal."""

    def __init__(self, registry_path: Path):
        self.registry_path = Path(registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self._skills: Dict[str, RegisteredUISkill] = {}
        self._load()

    def _load(self) -> None:
        if self.registry_path.exists():
            try:
                data = json.loads(self.registry_path.read_text(encoding="utf-8"))
                for sid, item in data.get("skills", {}).items():
                    self._skills[sid] = RegisteredUISkill(**item)
            except Exception:
                self._skills = {}

    def _save(self) -> None:
        payload = {
            "categories": CANONICAL_CATEGORIES,
            "skills": {sid: s.to_dict() for sid, s in self._skills.items()},
        }
        self.registry_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def register_skill(self, skill: RegisteredUISkill) -> RegisteredUISkill:
        if not skill.version_or_revision:
            skill.version_or_revision = "unknown"
        if skill.category not in CANONICAL_CATEGORIES and skill.category not in skill.custom_categories:
            skill.custom_categories.append(skill.category)
        self._skills[skill.id] = skill
        self._save()
        return skill

    def get_skill(self, skill_id: str) -> Optional[RegisteredUISkill]:
        return self._skills.get(skill_id)

    def list_skills(self, category: Optional[str] = None) -> List[RegisteredUISkill]:
        vals = list(self._skills.values())
        if category:
            cat_l = category.lower()
            return [
                s for s in vals
                if s.category.lower() == cat_l or any(c.lower() == cat_l for c in s.custom_categories)
            ]
        return vals

    def search(self, query: str) -> List[RegisteredUISkill]:
        q = query.lower().strip()
        return [
            s for s in self._skills.values()
            if q in s.id.lower() or q in s.name.lower() or q in s.description.lower()
        ]

    def detect_update(self, skill_id: str, upstream_revision: Optional[str]) -> Dict[str, Any]:
        local = self._skills.get(skill_id)
        if not local:
            return {"skill_id": skill_id, "update_available": False, "reason": "Not registered"}
        rev = upstream_revision or "unknown"
        if rev == "unknown" or local.version_or_revision == "unknown":
            return {
                "skill_id": skill_id,
                "update_available": rev != local.version_or_revision and rev != "unknown",
                "local_revision": local.version_or_revision,
                "upstream_revision": rev,
            }
        return {
            "skill_id": skill_id,
            "update_available": rev != local.version_or_revision,
            "local_revision": local.version_or_revision,
            "upstream_revision": rev,
        }

    def remove_skill(self, skill_id: str) -> bool:
        if skill_id in self._skills:
            del self._skills[skill_id]
            self._save()
            return True
        return False
