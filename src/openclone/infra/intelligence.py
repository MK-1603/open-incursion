"""Infrastructure Intelligence, Free-Tier Registry, Budget Policy, and Pre-Deploy Validation."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional


@dataclass
class FreeTierPlan:
    provider: str
    service: str
    plan: str
    price_usd_month: float
    monthly_limits: str
    storage_limits: str
    bandwidth_limits: str
    compute_limits: str
    inactivity_rules: str
    source_url: str
    last_verified: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class FreeTierRegistry:
    PLANS: List[FreeTierPlan] = [
        FreeTierPlan("vercel", "Frontend Hosting", "Hobby", 0.0, "100 GB bandwidth / mo", "Deployment limits apply", "100 GB", "Serverless execution limits", "Non-commercial Hobby terms", "https://vercel.com/pricing", "2026-12-07"),
        FreeTierPlan("render", "Backend Hosting", "Free", 0.0, "750 free instance hours", "Ephemeral disk", "100 GB", "512 MB RAM / 0.1 CPU", "Spins down after 15m inactivity", "https://render.com/pricing", "2026-12-07"),
        FreeTierPlan("neon", "PostgreSQL", "Free", 0.0, "100 CU-hours / mo", "0.5 GB storage", "5 GB egress", "0.25-2 CU", "Scales to zero after 5m inactivity", "https://neon.tech/pricing", "2026-12-07"),
        FreeTierPlan("cloudinary", "Media Storage", "Free", 0.0, "25 credits / mo", "25 GB storage or bandwidth/transforms", "25 GB", "On-the-fly transforms", "Subject to monthly credit cap", "https://cloudinary.com/pricing", "2026-12-07"),
        FreeTierPlan("upstash", "Redis Cache", "Free", 0.0, "500k commands / mo", "256 MB data", "50 GB", "Serverless", "1 free database limit", "https://upstash.com/pricing", "2026-12-07"),
        FreeTierPlan("resend", "Transactional Email", "Free", 0.0, "3,000 emails / mo (100/day)", "N/A", "N/A", "API", "Daily cap 100/day", "https://resend.com/pricing", "2026-12-07"),
    ]

    def list_all(self) -> List[Dict[str, Any]]:
        return [p.to_dict() for p in self.PLANS]


class BudgetPolicyManager:
    def __init__(self, mode: str = "free-tier-first", max_monthly_usd: float = 0.0) -> None:
        self.mode = mode
        self.max_monthly_usd = max_monthly_usd

    def check_action(self, estimated_cost_usd: float, *, approved: bool = False) -> Dict[str, Any]:
        if estimated_cost_usd > self.max_monthly_usd and not approved:
            return {
                "allowed": False,
                "blocked": True,
                "reason": f"APPROVAL REQUIRED: Estimated cost ${estimated_cost_usd:.2f}/mo exceeds budget ${self.max_monthly_usd:.2f}/mo.",
            }
        return {"allowed": True, "blocked": False, "estimated_cost_usd": estimated_cost_usd}


class InfrastructurePlanner:
    def __init__(self) -> None:
        self.free_tiers = FreeTierRegistry()

    def recommend_profile(self, project_name: str, environment: str = "development") -> Dict[str, Any]:
        return {
            "project": {"name": project_name, "environment": environment},
            "frontend": {"provider": "vercel"},
            "backend": {"provider": "render"},
            "database": {"provider": "neon", "engine": "postgresql", "orm": "drizzle"},
            "authentication": {"provider": "better-auth"},
            "storage": {"provider": "cloudinary"},
            "cache": {"provider": "upstash"},
            "email": {"provider": "resend"},
            "deployment": {"preview": True, "production_approval": "required"},
            "budget": {"mode": "free-tier-first", "paid_services": "approval_required"},
        }


class InfrastructureCompatibilityEngine:
    @staticmethod
    def validate_profile(profile: Dict[str, Any]) -> Dict[str, Any]:
        errors: List[str] = []
        for section in ("project", "database", "authentication"):
            if section not in profile:
                errors.append(f"Missing required infrastructure section: '{section}'")
        db_orm = (profile.get("database") or {}).get("orm", "")
        if db_orm == "prisma":
            errors.append("Prisma is disallowed by default OpenClone architecture; use Drizzle ORM.")
        return {"valid": len(errors) == 0, "errors": errors}
