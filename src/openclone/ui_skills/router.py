"""UI Skills Routing Engine & Existing OpenClone Agent Mapping (Phases 5 & 8)."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

from src.openclone.ui_skills.manager import CURATED_UI_SKILLS, UISkillManager


# Maps UI skill domains to existing OpenClone SpecialistCatalog agents (zero duplicates)
EXISTING_AGENT_MAPPING: Dict[str, str] = {
    "design_system": "design-system-agent",
    "ui_ux_designer": "ui-designer-agent",
    "frontend_engineer": "frontend-developer-agent",
    "animation_engineer": "creative-agent",
    "accessibility_engineer": "accessibility-agent",
    "frontend_qa": "automation-testing-agent",
    "design_auditor": "code-review-agent",
}


@dataclass
class SkillRouteResult:
    intent: str
    task_type: str
    detected_stack: List[str]
    selected_skills: List[str]
    target_agents: List[str]
    progressive_disclosure_capped: bool
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class UISkillRouter:
    """Progressive-disclosure router (prefers 1 skill, max 3) mapped to existing agents."""

    def __init__(self, manager: Optional[UISkillManager] = None):
        self.manager = manager

    def route(self, user_request: str, max_skills: int = 3) -> SkillRouteResult:
        cap = min(max(1, max_skills), 3)
        text = user_request.lower()

        # 1. Stack Detection
        stack: List[str] = []
        if any(k in text for k in ("react", "next", "nextjs", "tsx", "jsx")):
            stack.append("react")
        if any(k in text for k in ("tailwind", "css", "html")):
            stack.append("css")
        if any(k in text for k in ("framer", "motion", "animation", "3d")):
            stack.append("motion")
        if not stack:
            stack.append("web")

        # 2. Intent & Task Classification -> Minimal Skill Selection (1-3)
        selected: List[str] = []
        agents: List[str] = []
        intent = "UI_GENERAL"
        task_type = "design"

        if "react" in stack and any(k in text for k in ("review", "audit", "improve", "refactor")):
            intent = "REACT_REVIEW"
            task_type = "code_review"
            selected = ["improve-react"]
            agents = [EXISTING_AGENT_MAPPING["frontend_engineer"]]
        elif any(k in text for k in ("animation", "motion", "transition", "3d", "framer")):
            intent = "ANIMATION_AUDIT"
            task_type = "motion"
            selected = ["improve-animations"]
            agents = [EXISTING_AGENT_MAPPING["animation_engineer"]]
        elif any(k in text for k in ("accessibility", "a11y", "wcag", "screen reader", "keyboard")):
            intent = "ACCESSIBILITY_AUDIT"
            task_type = "accessibility"
            selected = ["accessibility-engineering"]
            agents = [EXISTING_AGENT_MAPPING["accessibility_engineer"]]
        elif any(k in text for k in ("audit", "review", "improve", "polish")):
            intent = "EXISTING_UI_AUDIT"
            task_type = "audit"
            selected = ["improve-ui"]
            agents = [EXISTING_AGENT_MAPPING["design_auditor"]]
        elif any(k in text for k in ("redesign", "landing", "dashboard", "create", "build")):
            intent = "UI_REDESIGN"
            task_type = "design_and_build"
            selected = ["frontend-design", "ui-skills-root"]
            agents = [EXISTING_AGENT_MAPPING["ui_ux_designer"], EXISTING_AGENT_MAPPING["design_system"]]
        else:
            selected = ["ui-skills-root"]
            agents = [EXISTING_AGENT_MAPPING["design_system"]]

        # Include any matching installed custom skills up to cap
        if self.manager:
            for item in self.manager.search(intent.split("_")[0].lower()):
                if item.id not in selected and len(selected) < cap:
                    selected.append(item.id)

        return SkillRouteResult(
            intent=intent,
            task_type=task_type,
            detected_stack=stack,
            selected_skills=selected[:cap],
            target_agents=list(dict.fromkeys(agents)),
            progressive_disclosure_capped=len(selected) <= 3,
        )
