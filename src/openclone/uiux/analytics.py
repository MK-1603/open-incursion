"""Post-Launch UX Analytics & Continuous Optimization Engine.

Closes the design lifecycle by translating live user telemetry, funnel drops,
error spikes, and Core Web Vitals into continuous design improvement proposals.
Respects user privacy with zero PII serialization.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class UXIssueCategory(str, Enum):
    USABILITY_FRICTION = "usability-friction"
    CONVERSION_DROP = "conversion-drop"
    PERFORMANCE_SLOWDOWN = "performance-slowdown"
    ERROR_SPIKE = "error-spike"


@dataclass
class UXInteractionTelemetry:
    """Aggregated anonymous interaction metric."""
    route: str
    component_target: str
    avg_interaction_latency_ms: float
    abandonment_rate: float
    error_count: int
    cls_score: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "route": self.route,
            "target": self.component_target,
            "latency_ms": round(self.avg_interaction_latency_ms, 1),
            "abandonment_rate": round(self.abandonment_rate, 3),
            "errors": self.error_count,
            "cls": round(self.cls_score, 3),
        }


@dataclass
class DesignImprovementProposal:
    """Actionable proposal to remediate an observed post-launch UX issue."""
    proposal_id: str
    category: UXIssueCategory
    target_view: str
    problem_summary: str
    evidence: str
    recommended_design_change: str
    affected_tokens_or_components: List[str]
    estimated_impact: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "proposal_id": self.proposal_id,
            "category": self.category.value,
            "target_view": self.target_view,
            "problem": self.problem_summary,
            "evidence": self.evidence,
            "recommendation": self.recommended_design_change,
            "affected_components": self.affected_tokens_or_components,
            "estimated_impact": self.estimated_impact,
        }


class PostLaunchUXIntelligenceEngine:
    """Evaluates telemetry data and generates structured design optimization iterations."""

    def evaluate_telemetry(self, telemetry_batch: List[UXInteractionTelemetry]) -> List[DesignImprovementProposal]:
        proposals: List[DesignImprovementProposal] = []
        counter = 1

        for item in telemetry_batch:
            # 1. High Abandonment / Friction
            if item.abandonment_rate > 0.25:
                proposals.append(DesignImprovementProposal(
                    proposal_id=f"DIP-{counter:03d}",
                    category=UXIssueCategory.USABILITY_FRICTION,
                    target_view=item.route,
                    problem_summary=f"High abandonment rate ({item.abandonment_rate:.1%}) on target '{item.component_target}'.",
                    evidence=f"Observed abandonment {item.abandonment_rate:.1%} exceeds threshold 25%.",
                    recommended_design_change="Apply Progressive Disclosure to break form down or convert to Inline Editing.",
                    affected_tokens_or_components=[item.component_target, "ProgressiveDisclosure"],
                    estimated_impact="Reduces task friction and cognitive overload.",
                ))
                counter += 1

            # 2. Cumulative Layout Shift
            if item.cls_score > 0.05:
                proposals.append(DesignImprovementProposal(
                    proposal_id=f"DIP-{counter:03d}",
                    category=UXIssueCategory.PERFORMANCE_SLOWDOWN,
                    target_view=item.route,
                    problem_summary=f"Layout shifting detected (CLS {item.cls_score:.3f} > 0.05).",
                    evidence=f"CLS score {item.cls_score} violates Core Web Vitals target.",
                    recommended_design_change="Add content-shaped Skeleton screen placeholder with fixed aspect-ratio bounds.",
                    affected_tokens_or_components=["Skeleton", "ContainerMaxHeights"],
                    estimated_impact="Eliminates layout shift and stabilizes visual rendering.",
                ))
                counter += 1

            # 3. High Error Count
            if item.error_count > 10:
                proposals.append(DesignImprovementProposal(
                    proposal_id=f"DIP-{counter:03d}",
                    category=UXIssueCategory.ERROR_SPIKE,
                    target_view=item.route,
                    problem_summary=f"High error count ({item.error_count} errors) on '{item.component_target}'.",
                    evidence=f"Repeated validation or network failures on control.",
                    recommended_design_change="Upgrade error microcopy with compassionate guidance and inline retry action.",
                    affected_tokens_or_components=["Alert", "HelperText", "InputValidation"],
                    estimated_impact="Improves user recovery success rate.",
                ))
                counter += 1

        return proposals
