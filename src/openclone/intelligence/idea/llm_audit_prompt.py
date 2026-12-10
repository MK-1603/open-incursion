"""
OpenClone IIPD - Multi-LLM Review Prompt Synthesizer.

Generates self-contained, high-context markdown prompts for peer-reviewing
and stress-testing Set D blueprints across ChatGPT, Claude.ai, Gemini, and Grok.
"""

from typing import Dict, Any, Optional


class MultiLLMPromptSynthesizer:
    """Generates universal adversarial audit prompts for external web LLMs."""

    def __init__(self, repo_url: str = "https://github.com/MK-1603/OpenClone"):
        self.repo_url = repo_url

    def generate_audit_prompt(
        self,
        project_name: str,
        category: str,
        set_a_summary: str,
        set_b_summary: str,
        set_c_summary: str,
        set_d_summary: str,
        blueprint_hash: str = "SHA256-PENDING",
    ) -> str:
        """Synthesizes the complete prompt ready for copy-pasting into ChatGPT/Claude/Gemini."""
        return f"""# OPENCLONE MASTER ARCHITECTURAL AUDIT & PEER REVIEW
You are acting as a Principal Enterprise Systems Architect, Senior Product Strategist, and Independent Cybersecurity Auditor.

I have generated a complete product architecture using the OpenClone Autonomous Engineering Framework:
OpenClone Repository: {self.repo_url}

================================================================================
PROJECT METADATA:
Project Name: {project_name}
Target Category: {category}
Architecture Standard: OpenClone AISDF v2.3
Canonical Hash: {blueprint_hash}
================================================================================

QUAD-SET ARCHITECTURAL BLUEPRINT (A, B, C, D):

### 1. SET A: PRIMARY & UNIQUE FEATURES
{set_a_summary}

### 2. SET B: COMPETITOR GAPS, LAGS & VULNERABILITIES
{set_b_summary}

### 3. SET C: BREAKTHROUGH ARCHITECTURAL SOLUTIONS
{set_c_summary}

### 4. SET D: MASTER CONSOLIDATED BLUEPRINT (SET D = SET A + B + C)
{set_d_summary}

================================================================================
YOUR MANDATORY AUDIT ASSIGNMENT:
1. GAP & LAG AUDIT: Inspect Set B and Set C. Did we miss any critical competitor latency lags, UX friction points, or architectural bottlenecks?
2. FEATURE COMPLETENESS SCORE (0-100): Evaluate whether Set D covers 100% of the functionality needed to launch a market-leading application.
3. SECURITY STRESS-TEST: Audit the architecture against OWASP Top 10, prompt injection attacks, and data exfiltration.
4. FRONTEND QUALITY CHECK: Confirm the design strictly avoids generic AI-slop (no purple gradients, no blurry glowing circles, proper 15 UI state coverage).
5. REFINEMENT RECOMMENDATIONS: Provide any immediate text additions or corrections to strengthen the PRD, TRD, or Implementation Plan before autonomous code generation.
"""
