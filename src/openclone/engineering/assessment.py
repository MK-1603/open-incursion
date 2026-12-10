"""Reusable Project-Specific Engineering Assessment Engine (including conditional ManMadhan Hub assessment)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.reverse_engineering.engine import ReverseEngineeringEngine
from src.openclone.reverse_engineering.models import ExecutionLevel


MANMADHAN_HUB_AREAS = [
    ("Next.js Frontend", "frontend-engineering", ["frontend-engineer", "ui-engineer"], ["ui-ux-engineering", "frontend-engineering"], ["TypeScript", "React", "Next.js"]),
    ("Express.js Backend", "backend-engineering", ["backend-engineer", "api-engineer"], ["backend-engineering", "api-engineering"], ["Node.js", "Express.js", "TypeScript"]),
    ("Neon PostgreSQL", "database-engineering", ["database-engineer", "data-architect"], ["database-engineering"], ["PostgreSQL", "SQL"]),
    ("Drizzle ORM", "database-engineering", ["database-engineer", "backend-engineer"], ["database-engineering", "skill.database.schema_migrations"], ["PostgreSQL", "TypeScript"]),
    ("Redis Caching", "backend-engineering", ["backend-engineer", "performance-engineer"], ["caching-engineering"], ["Redis"]),
    ("Authentication", "security-engineering", ["application-security-engineer", "iam-engineer"], ["saas-security-baseline"], ["TypeScript", "PostgreSQL"]),
    ("Authorization", "security-engineering", ["application-security-engineer", "iam-engineer"], ["saas-security-baseline", "multi-tenant-engineering"], ["PostgreSQL"]),
    ("API Gateway", "backend-engineering", ["api-engineer", "platform-engineer"], ["api-engineering", "rate-limit-engineering"], ["Node.js", "Express.js"]),
    ("AI Functionality", "ai-engineering", ["ai-engineer", "llm-engineer"], ["ai-engineering", "ai-context-engineering"], ["Large Language Models"]),
    ("Search & Discovery", "ai-engineering", ["rag-engineer", "backend-engineer"], ["ai-engineering", "database-engineering"], ["Embeddings", "PostgreSQL"]),
    ("RAG Pipelines", "ai-engineering", ["rag-engineer", "ai-engineer"], ["ai-engineering"], ["Retrieval-Augmented Generation", "Vector Databases"]),
    ("Observability", "devops-engineering", ["observability-engineer", "monitoring-engineer"], ["backend-observability-engineering"], ["Docker"]),
    ("Security", "security-engineering", ["security-architect", "devsecops-engineer"], ["saas-security-baseline", "harness-engineering"], ["Docker"]),
    ("Testing", "quality-assurance", ["qa-engineer", "sdet"], ["loop-engineering"], ["TypeScript", "Python"]),
    ("Deployment", "devops-engineering", ["platform-engineer", "devops-engineer"], ["harness-engineering"], ["Docker", "Kubernetes", "Vercel"]),
    ("Documentation", "technical-documentation", ["technical-writer", "documentation-engineer"], ["agent-engineering"], ["Markdown"]),
]


class ProjectAssessmentEngine:
    """Inspects an existing target repository cleanly; never fabricates inspection findings if absent."""

    @classmethod
    def assess_repository(cls, repo_path: Optional[Path], project_name: str = "TargetProject") -> Dict[str, Any]:
        if repo_path is None or not Path(repo_path).exists() or not Path(repo_path).is_dir():
            return {
                "project_name": project_name,
                "status": "PENDING_REPOSITORY",
                "repository_available": False,
                "message": (
                    f"Repository for '{project_name}' is unavailable on disk; assessment remains pending. "
                    "Re-run with a checked-out local repository path for concrete code, schema, and risk inspection."
                ),
                "areas_expected": [
                    {
                        "area": area,
                        "department": dept,
                        "required_roles": roles,
                        "required_skills": skills,
                        "relevant_technologies": techs,
                        "implementation_status": "PENDING_INSPECTION",
                    }
                    for area, dept, roles, skills, techs in MANMADHAN_HUB_AREAS
                ],
            }

        root = Path(repo_path).resolve()
        rev = ReverseEngineeringEngine(root).analyze(ExecutionLevel.LEVEL_1_STATIC)
        dep_names = {d.name.lower() for d in rev.dependencies}
        area_reports: List[Dict[str, Any]] = []

        alias_map = {
            "next.js": "next",
            "express.js": "express",
            "postgresql": "pg",
            "vector": "pgvector",
        }
        for area, dept, roles, skills, techs in MANMADHAN_HUB_AREAS:
            tokens = [alias_map.get(t.lower().split()[0], t.lower().split()[0].replace(".js", "")) for t in techs]
            tokens.append(area.lower().split()[0].replace(".js", ""))
            matched_deps = [d for d in dep_names if any(tok in d for tok in tokens)]
            implemented = bool(matched_deps)
            if area == "Testing":
                implemented = rev.quality.total_test_files > 0
            elif area == "Documentation":
                implemented = (root / "README.md").exists()
            elif area == "Security":
                implemented = len(rev.security_findings) == 0 and rev.total_files > 0

            area_reports.append({
                "area": area,
                "department": dept,
                "required_roles": roles,
                "required_skills": skills,
                "relevant_technologies": techs,
                "existing_implementation": "DETECTED" if implemented else "NOT_DETECTED",
                "missing_functionality": [] if implemented else [f"No confirmed runtime artifacts detected for {area}"],
                "technical_risks": [sf.description for sf in rev.security_findings[:3]] if area == "Security" else [],
                "recommended_improvements": [] if implemented else [f"Implement and test {area} contracts owned by {dept}."],
                "required_verification": f"Automated tests + verification by {', '.join(roles)}",
            })

        return {
            "project_name": project_name,
            "status": "ASSESSED",
            "repository_available": True,
            "root_path": str(root),
            "reverse_engineering_summary": rev.to_dict(),
            "areas": area_reports,
        }

    @classmethod
    def assess_manmadhan_hub(cls, repo_path: Optional[Path] = None) -> Dict[str, Any]:
        candidate = repo_path or (Path.cwd().parent / "ManMadhan Hub")
        return cls.assess_repository(candidate if Path(candidate).exists() else None, project_name="ManMadhan Hub")
