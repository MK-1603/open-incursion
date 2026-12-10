"""
OpenClone IIPD - Innovation Strategy, Moat Synthesis, and Subtractive Pruning.

Applies the 5 Value Lenses to identify defensible moats and prunes low-value,
high-complexity features ("Simplicity as a Feature").
"""

from typing import List, Dict, Tuple, Optional
from .models import FeatureProposal, FeatureTranche


class InnovationStrategyEngine:
    """Evaluates differentiation moats and applies subtractive feature pruning."""

    def __init__(self, simplicity_bias: bool = True):
        self.simplicity_bias = simplicity_bias

    def evaluate_subtractive_pruning(
        self, features: List[FeatureProposal]
    ) -> Tuple[List[FeatureProposal], List[FeatureProposal]]:
        """
        Identifies features that introduce unnecessary architectural complexity
        relative to customer value.
        Rules:
        - Customer Value <= 2.0 AND Technical Effort >= 4.0 ==> Marked for elimination.
        - If simplicity_bias is True: flags low-value features in MVP for pruning.
        """
        retained: List[FeatureProposal] = []
        subtracted: List[FeatureProposal] = []

        for f in features:
            if f.customer_value <= 2.0 and f.technical_effort >= 4.0:
                f.is_subtractive_recommendation = True
                f.tranche = FeatureTranche.REJECTED
                f.diagnostic_warnings.append("SUBTRACTIVE_PRUNING: Low customer value with excessive technical complexity.")
                subtracted.append(f)
            else:
                retained.append(f)

        return retained, subtracted

    def synthesize_moats(self, primary_category: str, raw_features: List[str]) -> List[Dict[str, str]]:
        """
        Synthesizes beyond-the-baseline defensible moats using the 5 Value Lenses:
        1. Workflow Compression
        2. Data & Compounding Intelligence
        3. Resilience & Local Autonomy
        4. Open Interoperability
        5. Simplicity / Subtractive Innovation
        """
        moats: List[Dict[str, str]] = []

        if primary_category == "ecommerce_marketplaces":
            moats.append({
                "lens": "Resilience & Local Autonomy",
                "title": "Decentralized Escrow / Zero-Fraud Row Locking",
                "differentiation": "Guarantees double-spending immunity and fraud-free transactions without expensive third-party escrow services.",
                "complexity": "MEDIUM"
            })
            moats.append({
                "lens": "Workflow Compression",
                "title": "Instant 1-Click Zero-Modal Checkout",
                "differentiation": "Eliminates multi-step checkout funnel; converts purchases instantly via pre-authorized local signatures.",
                "complexity": "LOW"
            })
        elif primary_category == "developer_tools":
            moats.append({
                "lens": "Resilience & Local Autonomy",
                "title": "Air-Gapped / Zero-Network Native Binary Execution",
                "differentiation": "Functions with zero telemetry or cloud dependencies, honoring developer privacy.",
                "complexity": "LOW"
            })
            moats.append({
                "lens": "Open Interoperability",
                "title": "Universal Model Context Protocol (MCP) Interface",
                "differentiation": "Mounts seamlessly into any modern AI IDE or agent without vendor lock-in.",
                "complexity": "LOW"
            })
        elif primary_category == "collaboration_tools":
            moats.append({
                "lens": "Data & Compounding Intelligence",
                "title": "Local-First CRDT Graph Synchronization",
                "differentiation": "True peer-to-peer real-time collaborative editing with zero data lock-in.",
                "complexity": "HIGH"
            })
        else:
            moats.append({
                "lens": "Simplicity as a Feature",
                "title": "Focused Minimalist Architecture",
                "differentiation": "Eliminates cognitive overhead and complex microservices in favor of ultra-reliable, focused utility.",
                "complexity": "LOW"
            })

        return moats
