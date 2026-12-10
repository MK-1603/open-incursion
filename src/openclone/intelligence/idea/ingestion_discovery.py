"""
OpenClone IIPD - Ingestion, Problem Discovery, and 24-Domain Category Intelligence.

Extracts semantic tokens, detects ambiguities, and maps project ideas to 24 domain schemas.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Tuple
import re


@dataclass
class CategoryDefinition:
    """Standardized schema for a product category."""
    category_id: str
    display_name: str
    primary_disciplines: List[str]          # Maps to ENG-01 through ENG-14
    keywords: List[str]
    mandatory_security_controls: List[str]
    typical_threat_vectors: List[str]
    default_anti_patterns: List[str]
    potential_regulations: List[str]


CATEGORY_REGISTRY: Dict[str, CategoryDefinition] = {
    "developer_tools": CategoryDefinition(
        category_id="developer_tools",
        display_name="Developer Tools & Infrastructure",
        primary_disciplines=["ENG-02", "ENG-06", "ENG-10"],
        keywords=["cli", "sdk", "compiler", "linter", "devops", "ci/cd", "debugger", "git", "terminal", "package", "yaml"],
        mandatory_security_controls=["Zero Telemetry by Default", "Signed Binaries", "Secret Redaction in Output"],
        typical_threat_vectors=["Supply Chain Poisoning", "Dependency Confusion", "Arbitrary Code Execution via Config"],
        default_anti_patterns=["Forced Cloud Login for Local Utility", "Silent Telemetry Ingress", "Bloated Dependency Trees"],
        potential_regulations=[]
    ),
    "autonomous_ai": CategoryDefinition(
        category_id="autonomous_ai",
        display_name="Autonomous AI & Agentic Systems",
        primary_disciplines=["ENG-08", "ENG-02", "ENG-11"],
        keywords=["agent", "swarm", "rag", "llm", "autonomous", "prompt", "vector", "embedding", "tool use", "mcp"],
        mandatory_security_controls=["Multi-Pass Redaction", "Sandboxed Tool Execution", "Strict Nonce-Guarded Human Approval"],
        typical_threat_vectors=["Indirect Prompt Injection", "Autonomous Privilege Escalation", "Context Window Hijacking"],
        default_anti_patterns=["Unconstrained Autonomous Shell Execution", "Unauthenticated Agent Interop"],
        potential_regulations=["EU AI Act (High-Risk Classification Check)"]
    ),
    "enterprise_saas": CategoryDefinition(
        category_id="enterprise_saas",
        display_name="Enterprise B2B SaaS",
        primary_disciplines=["ENG-01", "ENG-02", "ENG-05", "ENG-11"],
        keywords=["b2b", "saas", "multi-tenant", "rbac", "sso", "saml", "audit", "billing", "tenant", "organization"],
        mandatory_security_controls=["Tenant Data Isolation", "Role-Based Access Control", "Append-Only Audit Logging"],
        typical_threat_vectors=["Cross-Tenant Data Leakage", "Insecure Direct Object Reference (IDOR)", "Privilege Escalation"],
        default_anti_patterns=["Shared Tenant Tables Without Tenant ID Guards", "Missing Audit Trail on Admin Actions"],
        potential_regulations=["SOC 2 Type II", "ISO/IEC 27001"]
    ),
    "consumer_apps": CategoryDefinition(
        category_id="consumer_apps",
        display_name="Consumer Web & Mobile Applications",
        primary_disciplines=["ENG-01", "ENG-03", "ENG-04"],
        keywords=["consumer", "social", "mobile", "feed", "viral", "onboarding", "community", "gamification"],
        mandatory_security_controls=["Strict Session Management", "Rate Limiting", "CSRF / Content Security Policy"],
        typical_threat_vectors=["Credential Stuffing", "Account Takeover", "Client-Side Infiltration"],
        default_anti_patterns=["Excessive Permission Requests on First Launch", "Unresponsive Touch Targets"],
        potential_regulations=["GDPR", "CCPA / CPRA"]
    ),
    "ecommerce_marketplaces": CategoryDefinition(
        category_id="ecommerce_marketplaces",
        display_name="E-Commerce & Digital Marketplaces",
        primary_disciplines=["ENG-01", "ENG-02", "ENG-05"],
        keywords=["ecommerce", "shop", "cart", "checkout", "inventory", "store", "product", "merchant", "shoes", "orders"],
        mandatory_security_controls=["Idempotent Order Transactions", "Input Sanitization", "Inventory Row Locking"],
        typical_threat_vectors=["Double-Spending / Race Condition Checkout", "Price Tampering", "Fake Reviews"],
        default_anti_patterns=["Microservices for Simple MVP Store", "Client-Side Price Calculations"],
        potential_regulations=["PCI DSS (SAQ-A for hosted checkout, SAQ-D if processing cardholder data)"]
    ),
    "fintech": CategoryDefinition(
        category_id="fintech",
        display_name="FinTech & Financial Infrastructure",
        primary_disciplines=["ENG-02", "ENG-05", "ENG-11"],
        keywords=["fintech", "payment", "ledger", "banking", "wallet", "crypto", "trading", "fiat", "transfers", "escrow"],
        mandatory_security_controls=["Double-Entry Bookkeeping", "Strict Idempotency Keys", "Cryptographic Signatures"],
        typical_threat_vectors=["Transaction Replay", "Floating Point Rounding Inaccuracies", "Money Laundering Sybils"],
        default_anti_patterns=["Single-Entry Accounting Balances", "Floating Point Types for Monetary Values"],
        potential_regulations=["PCI DSS", "GLBA", "AML/KYC Requirements"]
    ),
    "healthtech": CategoryDefinition(
        category_id="healthtech",
        display_name="HealthTech & Digital Health",
        primary_disciplines=["ENG-01", "ENG-02", "ENG-11"],
        keywords=["health", "patient", "clinic", "doctor", "medical", "ehr", "emr", "fhir", "telehealth", "diagnosis"],
        mandatory_security_controls=["Encryption at Rest & In Transit", "Field-Level PHI Redaction", "Emergency Access Break-Glass Audit"],
        typical_threat_vectors=["PHI Exfiltration", "Improper Access to Medical Records", "Tampered Clinical Data"],
        default_anti_patterns=["Storing Medical Notes in Unencrypted Logs", "Unqualified Autonomous Diagnoses"],
        potential_regulations=["HIPAA / HITECH (if US Covered Entity/PHI)", "GDPR Article 9 (Special Category Data)"]
    ),
    "edtech": CategoryDefinition(
        category_id="edtech",
        display_name="EdTech & Learning Platforms",
        primary_disciplines=["ENG-01", "ENG-03"],
        keywords=["edtech", "course", "curriculum", "learning", "student", "teacher", "quiz", "grading", "lms"],
        mandatory_security_controls=["Minor PII Protection", "Cheating-Resilient Submissions", "Role Separation"],
        typical_threat_vectors=["Unauthorized Grade Tampering", "Exfiltration of Minor PII"],
        default_anti_patterns=["Exposing Quiz Answers in Client-Side JavaScript Bundles"],
        potential_regulations=["FERPA (US)", "COPPA (if under 13)"]
    ),
    "cybersecurity": CategoryDefinition(
        category_id="cybersecurity",
        display_name="Cybersecurity & Identity",
        primary_disciplines=["ENG-11", "ENG-02"],
        keywords=["security", "auth", "identity", "zero trust", "threat", "vulnerability", "siem", "encryption", "cve"],
        mandatory_security_controls=["Memory-Safe Implementations", "Formal Verification of Access Rules", "Timing-Safe Comparisons"],
        typical_threat_vectors=["Side-Channel Leakage", "Authentication Bypass", "Cryptographic Downgrade Attacks"],
        default_anti_patterns=["Custom Unaudited Encryption Algorithms"],
        potential_regulations=[]
    ),
    "data_analytics": CategoryDefinition(
        category_id="data_analytics",
        display_name="Data Analytics & BI Platforms",
        primary_disciplines=["ENG-09", "ENG-02"],
        keywords=["analytics", "bi", "dashboard", "olap", "duckdb", "warehouse", "reporting", "metrics", "chart"],
        mandatory_security_controls=["Query Resource Quotas", "SQL Injection / Parameterized Queries", "Masked PII Exports"],
        typical_threat_vectors=["Query DOS / Resource Exhaustion", "Data Leakage via Aggregations"],
        default_anti_patterns=["Executing Raw User SQL Without Query Governor"],
        potential_regulations=[]
    ),
    "collaboration_tools": CategoryDefinition(
        category_id="collaboration_tools",
        display_name="Collaboration & Productivity",
        primary_disciplines=["ENG-01", "ENG-04"],
        keywords=["collaboration", "realtime", "crdt", "websocket", "editor", "document", "sync", "presence", "notes"],
        mandatory_security_controls=["End-to-End Encryption Options", "Operational Transformation / CRDT Validation", "Channel Isolation"],
        typical_threat_vectors=["State Poisoning across Collaborative WebSockets", "Unauthorized Channel Snooping"],
        default_anti_patterns=["Centralized Polling for Real-Time State"],
        potential_regulations=[]
    ),
    "content_management": CategoryDefinition(
        category_id="content_management",
        display_name="Content Management & Publishing",
        primary_disciplines=["ENG-01", "ENG-04"],
        keywords=["cms", "blog", "publishing", "content", "markdown", "seo", "media", "articles"],
        mandatory_security_controls=["Stored XSS Sanitization", "CDN Edge Caching", "Asset Upload Verification"],
        typical_threat_vectors=["Stored XSS via Markdown / Rich Text", "Remote Code Execution via Uploaded SVGs"],
        default_anti_patterns=["Rendering Raw HTML Without DOMPurify"],
        potential_regulations=[]
    ),
    "social_networks": CategoryDefinition(
        category_id="social_networks",
        display_name="Social Networks & Communities",
        primary_disciplines=["ENG-01", "ENG-02", "ENG-04"],
        keywords=["social", "network", "activitypub", "followers", "feed", "posts", "moderation", "reputation"],
        mandatory_security_controls=["Content Moderation Queues", "Anti-Sybil Throttling", "Graph Query Depth Limits"],
        typical_threat_vectors=["Sybil Account Inundation", "Spam Flooding", "Graph Query Denials of Service"],
        default_anti_patterns=["Unbounded Deep Graph Traversal in API Responses"],
        potential_regulations=["EU Digital Services Act (DSA)"]
    ),
    "gaming_entertainment": CategoryDefinition(
        category_id="gaming_entertainment",
        display_name="Gaming & Interactive Entertainment",
        primary_disciplines=["ENG-04", "ENG-02"],
        keywords=["game", "gaming", "multiplayer", "physics", "rendering", "asset", "unreal", "unity", "ecs"],
        mandatory_security_controls=["Server-Authoritative Physics", "Anti-Cheat State Validation", "Tick Rate Throttling"],
        typical_threat_vectors=["Client-Side State Tampering / Speedhacks", "Packet Replay / Lag Switching"],
        default_anti_patterns=["Trusting Client Positions for Collision Authoritativeness"],
        potential_regulations=[]
    ),
    "iot_edge": CategoryDefinition(
        category_id="iot_edge",
        display_name="IoT, Hardware & Edge Computing",
        primary_disciplines=["ENG-12", "ENG-02"],
        keywords=["iot", "hardware", "edge", "mqtt", "coap", "sensor", "firmware", "wearable", "embedded", "ota"],
        mandatory_security_controls=["Cryptographically Signed OTA Firmware", "Hardware Secure Enclave Keys", "Rate-Limited Telemetry Ingress"],
        typical_threat_vectors=["Physical Device Tampering", "Compromised Firmware OTA Replay", "DDoS Ingress via Botnet Sensors"],
        default_anti_patterns=["Plaintext MQTT Transmission Over Internet"],
        potential_regulations=[]
    ),
    "legaltech": CategoryDefinition(
        category_id="legaltech",
        display_name="LegalTech & Contract Intelligence",
        primary_disciplines=["ENG-08", "ENG-02"],
        keywords=["legal", "contract", "clause", "compliance", "agreement", "redlining", "lawyer", "trademark", "patent"],
        mandatory_security_controls=["Tamper-Evident Document Hash Chaining", "Client-Attorney Privilege Isolation", "Deterministic Diff Engine"],
        typical_threat_vectors=["Document Forgery", "Unauthorized Exposure of Confidential M&A Contracts"],
        default_anti_patterns=["Unverified Generative Legal Advice Stated as Certified Counsel"],
        potential_regulations=[]
    ),
    "proptech": CategoryDefinition(
        category_id="proptech",
        display_name="PropTech & Real Estate",
        primary_disciplines=["ENG-01", "ENG-05"],
        keywords=["real estate", "property", "mls", "listing", "gis", "landlord", "tenant", "lease"],
        mandatory_security_controls=["Geospatial Spatial Query Indexing", "Tenant PII Segregation", "Fair Housing Guardrails"],
        typical_threat_vectors=["Scraping Floods", "Lease Document Tampering"],
        default_anti_patterns=["Unbounded Radius Geospatial Queries Crashing Relational DB"],
        potential_regulations=[]
    ),
    "logistics_supply": CategoryDefinition(
        category_id="logistics_supply",
        display_name="Logistics & Supply Chain",
        primary_disciplines=["ENG-02", "ENG-05"],
        keywords=["logistics", "supply chain", "fleet", "dispatch", "route", "warehouse", "tracking", "freight", "delivery"],
        mandatory_security_controls=["Tamper-Evident Manifest Logs", "Driver Geo-Privacy Off-Hours", "Idempotent Dispatch"],
        typical_threat_vectors=["GPS Spoofing", "Manifest Interception and Forgery"],
        default_anti_patterns=["Real-Time Vehicle Tracking Polling Relational Database Directly"],
        potential_regulations=[]
    ),
    "hrtech": CategoryDefinition(
        category_id="hrtech",
        display_name="HRTech & Talent Platforms",
        primary_disciplines=["ENG-01", "ENG-02"],
        keywords=["hr", "payroll", "ats", "recruiting", "talent", "employee", "benefits", "hiring", "resume"],
        mandatory_security_controls=["Strict Payroll Ledger Auditing", "Masked Resume Bias Data", "SOC 2 Type II Controls"],
        typical_threat_vectors=["Exfiltration of Social Security Numbers / Banking Info", "Algorithmic Hiring Bias"],
        default_anti_patterns=["Unchecked Generative Filtering Discarding Protected Classes"],
        potential_regulations=["EEOC Guidelines (US)", "NYC Local Law 144 (Automated Employment Decision Tools)"]
    ),
    "govtech": CategoryDefinition(
        category_id="govtech",
        display_name="GovTech & Civic Infrastructure",
        primary_disciplines=["ENG-01", "ENG-11"],
        keywords=["govtech", "government", "civic", "citizen", "public", "agency", "federal", "municipal"],
        mandatory_security_controls=["Section 508 Accessibility Compliance", "Strict Zero Trust Enclaves", "Comprehensive Open Records Logging"],
        typical_threat_vectors=["State-Sponsored Infiltration", "Civic Denial of Service Attacks"],
        default_anti_patterns=["Commercial Cloud Hosting for Classified Federal Workloads"],
        potential_regulations=["FedRAMP (if procured by US Federal Agencies)", "Section 508 (US Federal)"]
    ),
    "climatetech": CategoryDefinition(
        category_id="climatetech",
        display_name="ClimateTech & Sustainability",
        primary_disciplines=["ENG-09", "ENG-12"],
        keywords=["climate", "carbon", "esg", "solar", "renewable", "emission", "sustainability", "energy"],
        mandatory_security_controls=["Audited Sensor Telemetry Ingestion", "Verifiable Carbon Credit Double-Spend Guards"],
        typical_threat_vectors=["Greenwashing Data Falsification", "Telemetry Ingress Tampering"],
        default_anti_patterns=["Self-Reported Carbon Offsets Without Sensor Verification"],
        potential_regulations=["CSRD (EU)", "SEC Climate Disclosures"]
    ),
    "web3_decentralized": CategoryDefinition(
        category_id="web3_decentralized",
        display_name="Web3 & Decentralized Protocols",
        primary_disciplines=["ENG-02", "ENG-11"],
        keywords=["web3", "crypto", "blockchain", "smart contract", "decentralized", "solidity", "evm", "ipfs"],
        mandatory_security_controls=["Reentrancy Guards", "Formal Verification of Contracts", "Client-Side Private Key Isolation"],
        typical_threat_vectors=["Reentrancy Exploits", "Flash Loan Attacks", "Oracle Manipulation"],
        default_anti_patterns=["Storing Private Keys on Server Backend"],
        potential_regulations=[]
    ),
    "media_streaming": CategoryDefinition(
        category_id="media_streaming",
        display_name="Media, Audio/Video & Streaming",
        primary_disciplines=["ENG-04", "ENG-02"],
        keywords=["video", "audio", "streaming", "webrtc", "hls", "dash", "transcoding", "media", "live"],
        mandatory_security_controls=["Signed Media URLs", "DRM / Key Rotation", "Adaptive Bitrate Fallback"],
        typical_threat_vectors=["Bandwidth Inundation / Hotlinking", "DRM Stripping"],
        default_anti_patterns=["CPU-Bound Video Transcoding in Web Server Process"],
        potential_regulations=[]
    ),
    "robotics_automation": CategoryDefinition(
        category_id="robotics_automation",
        display_name="Robotics, Automation & Embedded Systems",
        primary_disciplines=["ENG-13", "ENG-12"],
        keywords=["robotics", "ros", "ros2", "slam", "kinematics", "automation", "actuator", "drone"],
        mandatory_security_controls=["Hardware Emergency Stop (E-Stop) Priority", "Deterministic Real-Time Watchdogs"],
        typical_threat_vectors=["Actuator Hijacking", "Command Injection via Telemetry Links"],
        default_anti_patterns=["Running Safety-Critical Control Loops Over Unreliable Non-Deterministic Networks"],
        potential_regulations=["ISO 10218 (Industrial Robots Safety)"]
    ),
}


class IdeaIngestionEngine:
    """Ingests raw project ideas, performs tokenization, and identifies categories and ambiguities."""

    def __init__(self, registry: Optional[Dict[str, CategoryDefinition]] = None):
        self.registry = registry or CATEGORY_REGISTRY

    def ingest_and_classify(self, raw_prompt: str, domain_hint: Optional[str] = None) -> Tuple[CategoryDefinition, List[CategoryDefinition], List[str]]:
        """
        Classifies an incoming concept into primary and secondary categories,
        and identifies critical ambiguity tokens.
        """
        text_lower = raw_prompt.lower()
        scores: Dict[str, int] = {cat_id: 0 for cat_id in self.registry}

        for cat_id, cat_def in self.registry.items():
            for kw in cat_def.keywords:
                if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                    scores[cat_id] += 3
            if cat_id in text_lower or cat_def.display_name.lower() in text_lower:
                scores[cat_id] += 5

        # Boost by domain hint if provided
        if domain_hint:
            hint_lower = domain_hint.lower()
            for cat_id, cat_def in self.registry.items():
                if cat_id in hint_lower or cat_def.display_name.lower() in hint_lower:
                    scores[cat_id] += 10

        sorted_cats = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        primary_id = sorted_cats[0][0] if sorted_cats and sorted_cats[0][1] > 0 else "consumer_apps"
        primary_cat = self.registry[primary_id]

        secondary_cats = [
            self.registry[cid] for cid, score in sorted_cats[1:4] if score > 2 and cid != primary_id
        ]

        ambiguities = self.detect_ambiguities(raw_prompt, primary_cat)
        return primary_cat, secondary_cats, ambiguities

    def detect_ambiguities(self, prompt: str, category: CategoryDefinition) -> List[str]:
        """Detects missing critical product definitions from prompt."""
        ambiguities = []
        text_lower = prompt.lower()

        # Check for core persona
        if not any(w in text_lower for w in ["for", "users", "engineers", "patients", "clients", "customers", "teams", "people"]):
            ambiguities.append("UNDEFINED_TARGET_PERSONA")

        # Check for monetization / model
        if not any(w in text_lower for w in ["free", "paid", "subscription", "pricing", "checkout", "charge", "monetize", "saas", "open source"]):
            ambiguities.append("UNDEFINED_BUSINESS_MODEL")

        # Check for primary transaction / action
        if len(prompt.split()) < 8:
            ambiguities.append("OVERLY_BRIEF_SPECIFICATION")

        return ambiguities
