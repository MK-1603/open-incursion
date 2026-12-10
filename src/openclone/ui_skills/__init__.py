"""OpenClone UI Skills Ecosystem Integration Package."""
from src.openclone.ui_skills.antigravity_adapter import AntigravitySkillAdapter, FrontmatterValidation
from src.openclone.ui_skills.connector import RegistryHealth, UISkillsRegistryConnector
from src.openclone.ui_skills.manager import (
    CANONICAL_CATEGORIES,
    CURATED_UI_SKILLS,
    RegisteredUISkill,
    UISkillManager,
)
from src.openclone.ui_skills.router import EXISTING_AGENT_MAPPING, SkillRouteResult, UISkillRouter

__all__ = [
    "AntigravitySkillAdapter",
    "CANONICAL_CATEGORIES",
    "CURATED_UI_SKILLS",
    "EXISTING_AGENT_MAPPING",
    "FrontmatterValidation",
    "RegisteredUISkill",
    "RegistryHealth",
    "SkillRouteResult",
    "UISkillManager",
    "UISkillRouter",
    "UISkillsRegistryConnector",
]
