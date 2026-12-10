"""Integrated UI/UX Skill Stack & Full Project Manager Engineering Checklist Generator."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional


INTEGRATED_UIUX_SKILLS: List[Dict[str, Any]] = [
    {"id": "ux-pro", "version": "1.0.0", "precedence": 8, "gate": "User Plan, Personas & IA mapped"},
    {"id": "ui-ux-engineering", "version": "2.3.0", "precedence": 9, "gate": "12-col Spatial Floorplan & Obsidian/Morphism craft"},
    {"id": "taste-skill", "version": "3.0.0", "precedence": 10, "gate": "Zero AI-slop & pre-build plan ready"},
    {"id": "design-system-engineering", "version": "1.0.0", "precedence": 12, "gate": "User-choice tokens & theme/morphism parity"},
    {"id": "responsive-engineering", "version": "1.0.0", "precedence": 14, "gate": "11-tier viewports & 0 overflow"},
    {"id": "accessibility-engineering", "version": "1.0.0", "precedence": 16, "gate": "WCAG 2.2 AA/AAA & keyboard nav"},
    {"id": "frontend-engineering", "version": "1.0.0", "precedence": 18, "gate": "15 app states, components & clean build"},
    {"id": "typography-standards", "version": "1.0.0", "precedence": 20, "gate": "Fluid clamp() scale & tabular-nums"},
    {"id": "motion-design", "version": "1.0.0", "precedence": 25, "gate": "Compositor-only & reduced-motion"},
]


@dataclass
class ChecklistItem:
    id: str
    phase: str
    category: str
    skill_id: str
    title: str
    verification_rule: str
    required: bool = True
    checked: bool = False


class ProjectChecklistGenerator:
    """Generates per-project PM, Branding/Assets, UI/UX, and Full-Stack Build-Flow checklists."""

    @classmethod
    def integrate_skills(cls, workspace_root: Optional[Path] = None) -> Dict[str, Any]:
        root = Path(workspace_root or Path.cwd()).resolve()
        resolved = []
        for s in INTEGRATED_UIUX_SKILLS:
            skill_md = root / "skills" / s["id"] / "SKILL.md"
            resolved.append({
                **s,
                "on_disk": skill_md.exists(),
                "path": str(skill_md) if skill_md.exists() else None,
            })
        return {
            "total_skills": len(resolved),
            "skills_present_on_disk": sum(1 for r in resolved if r["on_disk"]),
            "skills": resolved,
        }

    @classmethod
    def generate_checklist(cls, project_name: str, project_type: str = "saas") -> List[ChecklistItem]:
        """Generate complete PM + Topological Build-Flow checklist for any project archetype."""
        ptype = project_type.lower()
        items: List[ChecklistItem] = [
            # Phase 1: Product, User Plan & Personas
            ChecklistItem("PM-PLN-01", "1. User Plan & Personas", "Product Plan", "product-discovery", "Target personas, goals, pain points & KPIs documented", "Personas & User Plan signed off"),
            ChecklistItem("PM-UX-01", "1. User Plan & Personas", "User Journeys", "ux-pro", "Primary user journeys, edge cases & Given/When/Then acceptance criteria", "User flows verified"),
            # Phase 2: Brand, Logo & Assets
            ChecklistItem("PM-BRD-01", "2. Brand, Logo & Assets", "Logo System", "taste-skill", "Vector SVG logo symbol, wordmark & monochrome variants generated", "openclone_validate_logo PASS"),
            ChecklistItem("PM-AST-01", "2. Brand, Logo & Assets", "Media & Assets", "ui-ux-engineering", "Crisp SVG diagrams, favicons, OG social cards & zero broken asset links", "Asset audit clean"),
            # Phase 3: Spatial Floorplan & User-Choice Morphism
            ChecklistItem("PM-FLR-01", "3. Floorplan & Morphism", "Spatial Floorplan", "ui-ux-engineering", "12-column spatial floorplan with symmetric gutters emitted pre-build", "WireframeEngine PASS"),
            ChecklistItem("PM-MRP-01", "3. Floorplan & Morphism", "User-Choice Theme", "design-system-engineering", "User-selectable color theme & morphism (Obsidian, Glass, Neu, Swiss, Brutal)", "Semantic CSS tokens valid"),
            ChecklistItem("PM-SLP-01", "3. Floorplan & Morphism", "Anti-Slop Gate", "taste-skill", "Zero unmotivated gradients, artificial blur blobs, or filler pills", "audit-slop 0 issues"),
            # Phase 4: Build Flow 1 — Frontend & Components
            ChecklistItem("BF-FE-01", "4. Build: Frontend", "Components", "frontend-engineering", "Foundation, Navigation, Data, Feedback, Overlay & Layout components built", "6 component categories"),
            ChecklistItem("BF-FE-02", "4. Build: Frontend", "Responsive & A11y", "accessibility-engineering", "11-tier viewports (0 overflow), 44x44px targets, WCAG 2.2 AA contrast", "Viewport & a11y pass"),
            ChecklistItem("BF-FE-03", "4. Build: Frontend", "Motion & Type", "motion-design", "Fluid clamp() scale, tabular-nums & compositor-only reduced-motion", "CSS check pass"),
            # Phase 5: Build Flow 2 — Backend & APIs
            ChecklistItem("BF-BE-01", "5. Build: Backend", "API Contracts", "api-engineering", "Type-safe endpoints, OpenAPI/RFC 7807 errors, rate limits & idempotency", "API tests pass"),
            # Phase 6: Build Flow 3 — Database & Data
            ChecklistItem("BF-DB-01", "6. Build: Database", "Schema & Migrations", "database-engineering", "Normalized schema, indexes, zero-downtime migrations & tenant RLS", "Migration & integrity check"),
            # Phase 7: Build Flow 4 — AI / ML & Agents
            ChecklistItem("BF-AI-01", "7. Build: AI & Agents", "Model & Guardrails", "ai-engineering", "Model routing/fallback, prompt-injection defense & context budgets", "AI eval & safety pass"),
            # Phase 8: Build Flow 5 — Integrations, Security & Release Gate
            ChecklistItem("BF-INT-01", "8. Build: Integrations & Security", "MCP / A2A & Webhooks", "api-engineering", "MCP/A2A contracts authenticated, schema-validated & retry-safe", "Integration tests pass"),
            ChecklistItem("BF-SEC-01", "8. Build: Integrations & Security", "Security & Gate", "saas-security-baseline", "19-point security baseline, secret redaction & human approval gate", "openclone gate PASS"),
        ]

        if ptype in ("dashboard", "saas", "web_application"):
            items.append(
                ChecklistItem("BF-FE-04", "4. Build: Frontend", "15 App States", "frontend-engineering", "INITIAL, LOADING, EMPTY, ERROR, SUCCESS & auth states implemented", "State machine verified")
            )
        elif ptype in ("landing_page", "public_site", "website"):
            items.append(
                ChecklistItem("BF-FE-05", "4. Build: Frontend", "SEO & Conversion", "taste-skill", "Clear above-the-fold hero, single primary CTA & semantic h1->h2->h3", "SEO & hero verified")
            )
        return items

    @classmethod
    def render_markdown(cls, project_name: str, project_type: str = "saas") -> str:
        items = cls.generate_checklist(project_name, project_type)
        lines = [
            f"# {project_name} — Project Manager & Full-Stack Checklist (`{project_type}`)",
            "",
            "| ID | Phase | Category | Skill | Requirement | Verification Rule | Status |",
            "|---|---|---|---|---|---|---|",
        ]
        for it in items:
            mark = "[x]" if it.checked else "[ ]"
            lines.append(f"| `{it.id}` | {it.phase} | {it.category} | `{it.skill_id}` | {it.title} | {it.verification_rule} | {mark} |")
        return "\n".join(lines) + "\n"
