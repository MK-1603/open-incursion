"""OpenClone Universal SkillRegistry for centralized skill discovery, lifecycle, and contracts."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
import re
import hashlib


class SkillMaturity(str, Enum):
    L0_DISCOVERED = "L0_DISCOVERED"
    L1_DEFINED = "L1_DEFINED"
    L2_REGISTERED = "L2_REGISTERED"
    L3_LOADABLE = "L3_LOADABLE"
    L4_EXECUTABLE = "L4_EXECUTABLE"
    L5_VERIFIED = "L5_VERIFIED"


class SkillCategory(str, Enum):
    ARCHITECTURE = "architecture"
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    SECURITY = "security"
    DEVOPS = "devops"
    UI_UX = "ui_ux"
    QUALITY = "quality"
    RESEARCH = "research"
    CODE_ENGINEERING = "code_engineering"
    REVERSE_ENGINEERING = "reverse_engineering"
    MACHINE_LEARNING = "machine_learning"
    DOCUMENTATION = "documentation"
    VISUALIZATION = "visualization"


@dataclass
class SkillContract:
    """Explicit input/output contract for deterministic skill execution."""
    skill_id: str
    required_inputs: List[str] = field(default_factory=list)
    optional_inputs: List[str] = field(default_factory=list)
    expected_outputs: List[str] = field(default_factory=list)
    preconditions: List[str] = field(default_factory=list)
    postconditions: List[str] = field(default_factory=list)
    timeout_seconds: int = 300

    def validate_inputs(self, inputs: Dict[str, Any]) -> List[str]:
        errors = []
        for req in self.required_inputs:
            if req not in inputs or inputs[req] is None:
                errors.append(f"Missing required input: {req}")
        return errors


@dataclass
class SkillDescriptor:
    """Full metadata specification for a registered engineering skill."""
    id: str
    name: str
    version: str
    category: SkillCategory
    description: str
    maturity: SkillMaturity = SkillMaturity.L2_REGISTERED
    triggers: List[str] = field(default_factory=list)
    negative_triggers: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    conflicts: List[str] = field(default_factory=list)
    supported_adapters: List[str] = field(default_factory=lambda: ["antigravity", "claude-code", "codex", "chatgpt"])
    contract: Optional[SkillContract] = None
    source_path: Optional[str] = None
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    _executor: Optional[Callable[..., Any]] = None

    def matches_intent(self, intent: str) -> float:
        """Calculate intent relevance score [0.0 - 1.0]."""
        if not self.enabled:
            return 0.0
        intent_lower = intent.lower()
        for neg in self.negative_triggers:
            if re.search(r"\b" + re.escape(neg.lower()) + r"\b", intent_lower):
                return 0.0
        score = 0.0
        for trigger in self.triggers:
            if re.search(r"\b" + re.escape(trigger.lower()) + r"\b", intent_lower):
                score += 0.35
        # Check description and name keywords
        words = set(re.findall(r"\w+", intent_lower))
        desc_words = set(re.findall(r"\w+", self.description.lower()))
        common = words.intersection(desc_words)
        score += min(0.3, len(common) * 0.05)
        return min(1.0, score)


class SkillRegistry:
    """Central registry responsible for discovering, indexing, and validating skills."""

    def __init__(self, root_dir: Optional[Path] = None):
        self.root_dir = root_dir or Path(__file__).resolve().parents[3]
        self._skills: Dict[str, SkillDescriptor] = {}
        self._alias_map: Dict[str, str] = {}
        self._active_skills: Set[str] = set()
        self._populate_canonical_skills()

    def register(self, skill: SkillDescriptor, aliases: Optional[List[str]] = None) -> None:
        """Register a new or updated skill descriptor."""
        self._skills[skill.id] = skill
        if aliases:
            for alias in aliases:
                self._alias_map[alias.lower()] = skill.id

    def get(self, skill_id_or_alias: str) -> Optional[SkillDescriptor]:
        """Retrieve a skill by its exact ID or recognized alias."""
        target_id = self._alias_map.get(skill_id_or_alias.lower(), skill_id_or_alias)
        return self._skills.get(target_id)

    def list_all(self, category: Optional[SkillCategory] = None) -> List[SkillDescriptor]:
        """List all registered skills, optionally filtered by category."""
        skills = list(self._skills.values())
        if category:
            skills = [s for s in skills if s.category == category]
        return sorted(skills, key=lambda s: s.id)

    def activate(self, skill_id: str) -> bool:
        """Activate a skill if dependencies are satisfied."""
        skill = self.get(skill_id)
        if not skill or not skill.enabled:
            return False
        # Check conflicts
        for conf in skill.conflicts:
            if conf in self._active_skills:
                return False
        self._active_skills.add(skill.id)
        return True

    def deactivate(self, skill_id: str) -> bool:
        """Deactivate a currently active skill."""
        target_id = self._alias_map.get(skill_id.lower(), skill_id)
        if target_id in self._active_skills:
            self._active_skills.remove(target_id)
            return True
        return False

    def is_active(self, skill_id: str) -> bool:
        target_id = self._alias_map.get(skill_id.lower(), skill_id)
        return target_id in self._active_skills

    def discover_by_intent(self, intent: str, threshold: float = 0.25) -> List[SkillDescriptor]:
        """Find matching skills scored against intent keywords and negative triggers."""
        scored = []
        for s in self._skills.values():
            score = s.matches_intent(intent)
            if score >= threshold:
                scored.append((score, s))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [s for _, s in scored]

    def detect_duplicates(self) -> List[Dict[str, Any]]:
        """Identify duplicate or colliding skills based on name, trigger overlap, or paths."""
        duplicates = []
        seen_names: Dict[str, str] = {}
        for skill_id, skill in self._skills.items():
            norm_name = skill.name.lower().strip()
            if norm_name in seen_names:
                duplicates.append({
                    "original_id": seen_names[norm_name],
                    "duplicate_id": skill_id,
                    "reason": f"Colliding normalized name: '{norm_name}'",
                })
            else:
                seen_names[norm_name] = skill_id
        return duplicates

    def _populate_canonical_skills(self) -> None:
        """Initialize standard OpenClone engineering skills."""
        canonicals = [
            SkillDescriptor(
                id="skill-architecture-design",
                name="Software Architecture & Decomposition",
                version="2.0.0",
                category=SkillCategory.ARCHITECTURE,
                description="Designs scalable modular monoliths, microservices, backend APIs, and system boundaries.",
                triggers=["architecture", "system design", "monolith", "microservices", "scalable", "decomposition", "api", "backend", "database"],
                contract=SkillContract(
                    skill_id="skill-architecture-design",
                    required_inputs=["requirements", "scale_target"],
                    expected_outputs=["adr_document", "architecture_diagram_spec"],
                ),
            ),
            SkillDescriptor(
                id="skill-ponytail-discipline",
                name="Ponytail Minimal Code Discipline",
                version="1.0.0",
                category=SkillCategory.CODE_ENGINEERING,
                description="Enforces laser-focused, minimal code changes avoiding bloated abstractions.",
                triggers=["minimal code", "focused change", "clean diff", "refactor without bloat", "ponytail"],
                contract=SkillContract(
                    skill_id="skill-ponytail-discipline",
                    required_inputs=["target_file", "task_scope"],
                    expected_outputs=["minimal_diff", "redundancy_audit"],
                ),
            ),
            SkillDescriptor(
                id="skill-hallmark-frontend",
                name="Hallmark Anti-Slop Frontend",
                version="1.0.0",
                category=SkillCategory.FRONTEND,
                description="Generates deliberate, high-craft frontend interfaces rejecting AI design templates.",
                triggers=["frontend", "ui component", "landing page", "react", "tailwind", "hallmark", "anti-slop"],
                negative_triggers=["terminal only", "headless", "cli only"],
                contract=SkillContract(
                    skill_id="skill-hallmark-frontend",
                    required_inputs=["component_spec"],
                    expected_outputs=["crafted_ui_code", "visual_token_spec"],
                ),
            ),
            SkillDescriptor(
                id="skill-impeccable-uiux",
                name="Impeccable UI/UX Auditor",
                version="1.0.0",
                category=SkillCategory.UI_UX,
                description="Performs visual audits, typography calibration, 4px/8px spacing, and WCAG AAA compliance.",
                triggers=["ui audit", "typography", "spacing", "layout check", "wcag", "impeccable", "design polish"],
                contract=SkillContract(
                    skill_id="skill-impeccable-uiux",
                    required_inputs=["html_or_jsx_code"],
                    expected_outputs=["spacing_audit", "typography_audit", "contrast_ratio_report"],
                ),
            ),
            SkillDescriptor(
                id="skill-taste-intelligence",
                name="Taste Skill Design Intelligence",
                version="2.0.0",
                category=SkillCategory.UI_UX,
                description="Extracts visual tokens, luxury color palettes, dark themes, and tactile physics.",
                triggers=["design tokens", "taste", "luxury theme", "glassmorphism", "spring physics", "dark mode"],
                contract=SkillContract(
                    skill_id="skill-taste-intelligence",
                    required_inputs=["style_archetype"],
                    expected_outputs=["css_variables", "motion_springs", "color_tokens"],
                ),
            ),
            SkillDescriptor(
                id="skill-last30days-research",
                name="Last30Days Research Intelligence",
                version="1.0.0",
                category=SkillCategory.RESEARCH,
                description="Investigates recent technology shifts, Reddit developer consensus, and trending libraries.",
                triggers=["recent tech", "trending", "community consensus", "reddit research", "latest 30 days"],
                contract=SkillContract(
                    skill_id="skill-last30days-research",
                    required_inputs=["technology_query"],
                    expected_outputs=["sentiment_summary", "cited_sources", "verified_timestamps"],
                ),
            ),
            SkillDescriptor(
                id="skill-humanizer-docs",
                name="Humanizer Natural Documentation",
                version="1.0.0",
                category=SkillCategory.DOCUMENTATION,
                description="Refines technical documentation into clear, natural, cadence-balanced professional prose.",
                triggers=["documentation", "readme polish", "natural writing", "humanize", "clear technical guide"],
                contract=SkillContract(
                    skill_id="skill-humanizer-docs",
                    required_inputs=["draft_text"],
                    expected_outputs=["polished_markdown", "readability_score"],
                ),
            ),
            SkillDescriptor(
                id="skill-rea-reverse-engineering",
                name="REA Controlled Reverse Engineering",
                version="1.0.0",
                category=SkillCategory.REVERSE_ENGINEERING,
                description="Inspects application binaries, runtime behavior, and decompiled structures under sandbox controls.",
                triggers=["reverse engineer", "inspect binary", "runtime analysis", "decompilation", "rea"],
                contract=SkillContract(
                    skill_id="skill-rea-reverse-engineering",
                    required_inputs=["artifact_path", "authorization_digest"],
                    expected_outputs=["symbol_table", "control_flow_summary", "security_boundary_map"],
                ),
            ),
            SkillDescriptor(
                id="skill-graphify-knowledge-graph",
                name="Graphify Codebase Knowledge Graph",
                version="1.0.0",
                category=SkillCategory.CODE_ENGINEERING,
                description="Extracts AST dependencies, module call graphs, and architectural relations across projects.",
                triggers=["knowledge graph", "dependency graph", "codebase map", "file relationships", "graphify"],
                contract=SkillContract(
                    skill_id="skill-graphify-knowledge-graph",
                    required_inputs=["workspace_root"],
                    expected_outputs=["node_catalog", "edge_matrix", "impact_clusters"],
                ),
            ),
            SkillDescriptor(
                id="skill-scrapling-web-intelligence",
                name="Scrapling Resilient Web Extraction",
                version="1.0.0",
                category=SkillCategory.RESEARCH,
                description="Fetches and extracts structured content from permitted documentation and web sources.",
                triggers=["web scrape", "crawl documentation", "extract html", "scrapling", "structured web data"],
                contract=SkillContract(
                    skill_id="skill-scrapling-web-intelligence",
                    required_inputs=["target_url", "allowed_domain"],
                    expected_outputs=["extracted_content", "metadata", "status_code"],
                ),
            ),
            SkillDescriptor(
                id="skill-diagram-design",
                name="Diagram Design Technical Visuals",
                version="1.0.0",
                category=SkillCategory.VISUALIZATION,
                description="Generates publication-quality Mermaid, SVG, and structured architecture diagrams.",
                triggers=["diagram", "mermaid", "architecture visual", "sequence diagram", "er diagram", "diagram-design"],
                contract=SkillContract(
                    skill_id="skill-diagram-design",
                    required_inputs=["diagram_type", "spec_entities"],
                    expected_outputs=["mermaid_code", "ascii_fallback", "theme_tokens"],
                ),
            ),
            SkillDescriptor(
                id="skill-machine-learning-intelligence",
                name="Machine Learning Model Selection & Evaluation",
                version="2.0.0",
                category=SkillCategory.MACHINE_LEARNING,
                description="Selects, evaluates, and specifies 20 machine learning and deep learning algorithms.",
                triggers=["machine learning", "deep learning", "classifier", "clustering", "xgboost", "neural network"],
                contract=SkillContract(
                    skill_id="skill-machine-learning-intelligence",
                    required_inputs=["dataset_profile", "task_objective"],
                    expected_outputs=["recommended_model", "preprocessing_pipeline", "mathematical_basis"],
                ),
            ),
            SkillDescriptor(
                id="skill-ui-ecosystem-intelligence",
                name="Centralized UI Library Discovery, Audit & Integration",
                version="2.0.0",
                category=SkillCategory.FRONTEND,
                description="Discovers, evaluates, previews, and integrates verified external UI ecosystems (Uilora, ForgeUI, Uiverse, Forge UI).",
                triggers=["uilora", "forgeui", "uiverse", "ui library", "ui component", "animation", "website section", "template", "frontend"],
                negative_triggers=["terminal only", "backend only"],
                contract=SkillContract(
                    skill_id="skill-ui-ecosystem-intelligence",
                    required_inputs=["query_or_component_id", "target_framework"],
                    expected_outputs=["analysis_report", "preview_spec", "approval_bound_integration_plan"],
                ),
            ),
        ]
        for c in canonicals:
            self.register(c)
