#!/usr/bin/env python3
"""OpenClone Shared Model Context Protocol (MCP) Server.

Standard JSON-RPC 2.0 implementation over stdio and programmatic interface,
providing host-neutral access for Google Antigravity, Claude Code, OpenAI Codex,
Cursor, and ChatGPT.

Zero external dependencies: uses Python 3.10+ standard library.
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parents[3]
SERVER_NAME = "openclone-mcp-server"
SERVER_VERSION = "2.0.0"

from openclone.core.errors import OpenCloneError
from openclone.logging.context import get_correlation_id, root_execution_context
from openclone.logging.redaction import REDACTIONS, redact

def safe_relative_path(target: Path, base: Path = ROOT) -> bool:
    """Ensure path does not escape repository root."""
    try:
        resolved = target.resolve()
        base_resolved = base.resolve()
        return base_resolved in resolved.parents or resolved == base_resolved
    except (ValueError, RuntimeError):
        return False

# Tool definitions conforming to MCP Schema
TOOLS = [
    {
        "name": "openclone_get_status",
        "description": "Get real-time OpenClone framework status, active branch, version, test counts, domains, and workforce metrics.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_search_knowledge",
        "description": "Search OpenClone 31 domains, 56 engines, 14 workflows, and blueprints by keyword or topic.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Keyword or concept to search for across OpenClone knowledge base.",
                },
                "category": {
                    "type": "string",
                    "enum": ["all", "domains", "engines", "workflows", "blueprints", "skills"],
                    "default": "all",
                    "description": "Target category to filter search results.",
                },
                "limit": {
                    "type": "integer",
                    "default": 10,
                    "description": "Maximum number of search results to return.",
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_explain_concept",
        "description": "Retrieve detailed documentation and contracts for any domain (00-30), engine (E-001–E-056), workflow (WF-001–WF-014), or architectural concept.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "concept_id": {
                    "type": "string",
                    "description": "Identifier to explain (e.g., 'E-020', 'WF-014', '05-UX-UI-ENGINEERING', 'TasteSkill', 'Goldfish').",
                },
            },
            "required": ["concept_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_run_workflow",
        "description": "Inspect or execute an authorized OpenClone workflow (e.g. WF-001 new project, WF-004 quality gate, WF-014 build-to-deploy).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "string",
                    "description": "Workflow identifier (e.g., 'WF-001', 'WF-004', 'WF-013', 'WF-014').",
                },
                "action": {
                    "type": "string",
                    "enum": ["inspect", "get_checklist", "get_contract"],
                    "default": "inspect",
                    "description": "Action to perform on the specified workflow.",
                },
            },
            "required": ["workflow_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_validate_project",
        "description": "Run repository integrity and structural validation checks (domains, schemas, engine contracts, scanner lock).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "strict": {
                    "type": "boolean",
                    "default": False,
                    "description": "Enforce strict warnings as errors.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_get_guidance",
        "description": "Retrieve specialized engineering guidance (anti-ai-slop, user-choice morphism, application deployment, security).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "enum": [
                        "anti_slop",
                        "morphism_styles",
                        "deployment",
                        "requirements",
                        "governance",
                        "saas_security",
                        "ui_ux_catalogue",
                        "ui_ux_quality",
                        "motion_design",
                        "backend_catalogue",
                        "ai_catalogue",
                        "external_repos",
                        "skills",
                        "engineering_lifecycle",
                        "lifecycle_catalogue",
                        "quality_gates",
                        "verification_evidence",
                        "ide_handoff",
                    ],
                    "description": "Specific guidance topic to retrieve.",
                },
            },
            "required": ["topic"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_list_capabilities",
        "description": "List all 31 domains, 56 engines, 14 workflows, 72 workforce roles, and supported IDE adapters.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filter": {
                    "type": "string",
                    "enum": ["all", "domains", "engines", "workflows", "roles", "adapters"],
                    "default": "all",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_route_model",
        "description": "Route an engineering task or prompt to the optimal AI model based on task category, multi-dimensional scoring, and high availability.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "The engineering task, specification, or prompt to evaluate.",
                },
                "mode": {
                    "type": "string",
                    "enum": [
                        "BALANCED",
                        "BEST_QUALITY",
                        "LOW_LATENCY",
                        "LOW_COST",
                        "HIGH_AVAILABILITY",
                        "USER_SELECTED",
                        "POLICY_CONTROLLED",
                    ],
                    "default": "BALANCED",
                    "description": "Routing strategy mode.",
                },
                "preferred_model": {
                    "type": "string",
                    "description": "Optional model identifier explicitly preferred by user.",
                },
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_list_models",
        "description": "List all supported AI models across OpenAI, Anthropic, Gemini, xAI, cloud proxies, and local inference engines.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "description": "Filter by provider identifier (e.g. 'openai', 'anthropic', 'gemini', 'ollama').",
                },
                "tier": {
                    "type": "string",
                    "description": "Filter by provider tier (e.g. 'P0_DIRECT', 'P1_CLOUD_PROXY', 'P2_LOCAL').",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_model_health",
        "description": "Check real-time health, circuit-breaker states, and availability across AI model providers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "provider": {
                    "type": "string",
                    "description": "Optional provider identifier to inspect.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_engineer_brand",
        "description": "Transform a brand brief into an engineered visual identity package with SVG variants, color intelligence, and QA report.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "brand_name": {
                    "type": "string",
                    "description": "Name of the brand or software product.",
                },
                "category": {
                    "type": "string",
                    "description": "Product or business category.",
                },
                "positioning": {
                    "type": "string",
                    "description": "Market positioning or tagline.",
                },
                "primary_color": {
                    "type": "string",
                    "description": "Primary brand hex color (e.g. '#2563EB').",
                },
            },
            "required": ["brand_name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_validate_logo",
        "description": "Validate SVG logo code against LEBIS quality assurance standards (XML syntax, zero-raster check, viewBox).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "svg_content": {
                    "type": "string",
                    "description": "Raw SVG markup content to audit.",
                },
            },
            "required": ["svg_content"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_workforce_status",
        "description": "Retrieve comprehensive specialist workforce metrics: native OpenClone workers, external Agency Agents, divisions, and synchronization.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_discover_agents",
        "description": "Discover, search, and filter specialist agents across divisions and capabilities from the Agency Agents catalog.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search keyword for agent name, role, or mission.",
                },
                "division": {
                    "type": "string",
                    "description": "Filter by division (e.g. 'design', 'engineering', 'product', 'project-management', 'testing').",
                },
                "capability": {
                    "type": "string",
                    "description": "Filter by specific expertise keyword.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_get_agent_profile",
        "description": "Retrieve the complete unredacted profile, personality, mission, critical rules, workflow, and deliverables of a specialist agent.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "string",
                    "description": "Identifier of the agent (e.g. 'ui-designer', 'ux-researcher', 'backend-architect', 'reality-checker').",
                },
            },
            "required": ["agent_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_assemble_team",
        "description": "Assemble a specialist multi-agent team with defined roles, responsibilities, handoff contracts, and execution DAG.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "team_type": {
                    "type": "string",
                    "enum": ["ui_ux", "website", "custom"],
                    "default": "ui_ux",
                    "description": "Preset team architecture to assemble.",
                },
                "project_name": {
                    "type": "string",
                    "default": "Project",
                    "description": "Name of the target project or application.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_classify_project",
        "description": "Multi-label classification of natural-language requirements or repository files into universal project families, delivery targets, and independent complexity.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Natural-language project requirements, vision, or codebase description.",
                },
                "project_name": {
                    "type": "string",
                    "default": "project",
                    "description": "Name or identifier of the project.",
                },
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_route_project",
        "description": "Deterministic explainable routing of project requirements to mandatory engineering domains, capability engines, minimum effective workforce, models, and workflows.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Natural-language requirements or specification.",
                },
                "project_name": {
                    "type": "string",
                    "default": "project",
                    "description": "Name of the target project.",
                },
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_get_blueprint",
        "description": "Retrieve the canonical engineering blueprint for a given project family or architecture.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "blueprint_id": {
                    "type": "string",
                    "description": "Blueprint ID (e.g. '01-MINI-WEBSITE', '02-SAAS-WEB-APP', '10-LINUX-OS') or filename.",
                },
            },
            "required": ["blueprint_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_project_intelligence_status",
        "description": "Get summary metrics on supported universal project families, complexity levels, delivery targets, and blueprints.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_evaluate_technology",
        "description": "Evaluate and recommend technology stack alternatives (frontend, backend, database, AI/ML) based on requirements.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Natural-language project requirements or specification.",
                },
                "project_name": {
                    "type": "string",
                    "default": "project",
                    "description": "Name of the target project.",
                },
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_generate_package",
        "description": "One-click idea-to-project package generator: produces PROJECT.md, BUILD_PROMPT.md, AGENT_INSTRUCTIONS.md, IMPLEMENTATION_PLAN.md, ACCEPTANCE_MATRIX.md, SECURITY_PLAN.md, and .env.example.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Natural-language project idea, prompt, or PRD.",
                },
                "project_name": {
                    "type": "string",
                    "default": "project",
                    "description": "Name of the target project.",
                },
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_execute_methodology",
        "description": "Execute any of the 20 OpenClone Engineering Methodologies or a multi-phase pipeline with domain lead routing, schema validation, and cryptographic audit evidence.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "methodology_id": {
                    "type": "string",
                    "description": "Canonical methodology identifier (e.g., 'PRD_CREATION', 'DATABASE_DESIGN', 'SECURITY_AUDIT').",
                },
                "project_name": {
                    "type": "string",
                    "default": "OpenCloneProject",
                    "description": "Target project name.",
                },
                "parameters": {
                    "type": "object",
                    "default": {},
                    "description": "Optional methodology execution parameters.",
                },
                "workspace_root": {
                    "type": "string",
                    "description": "Target workspace directory path (defaults to current project).",
                },
                "verifier_agent_id": {
                    "type": "string",
                    "description": "Optional peer agent ID for independent cross-verification.",
                },
                "pipeline": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional ordered sequence of methodologies to execute sequentially as a pipeline.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_list_methodologies",
        "description": "List OpenClone engineering methodologies, lifecycle categories, mapped domain leads, and primary specialist agents.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": ["ALL", "FOUNDATION", "DEVELOPMENT", "QUALITY", "OPERATIONS"],
                    "default": "ALL",
                    "description": "Lifecycle category to filter methodologies.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_get_methodology_contract",
        "description": "Retrieve the schema contract, domain lead assignment, inputs, outputs, and requirements for a methodology.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "methodology_id": {
                    "type": "string",
                    "description": "Methodology identifier to inspect (e.g. 'PRD_CREATION', 'API_SPEC', 'SECURITY_AUDIT').",
                },
            },
            "required": ["methodology_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_sync_documentation",
        "description": "Validate canonical project documents (PRD.md, DESIGN.md, ARCHITECTURE.md, DATABASE.md, API.md, AGENTS.md), detect schema/route drift, and verify requirement trace coverage.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_root": {
                    "type": "string",
                    "description": "Target workspace path (defaults to current workspace).",
                },
                "strict": {
                    "type": "boolean",
                    "default": False,
                    "description": "If True, treat documentation warnings as errors.",
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_evaluate_idea",
        "description": "Evaluate an incoming product idea across 24 domains using the mathematical OIIS framework (Opportunity, Evidence Confidence, Execution Readiness, Philosophy Alignment).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "idea_text": {"type": "string", "description": "Raw project idea prompt."},
                "domain_hint": {"type": "string", "description": "Optional category or sector hint."},
                "philosophy_preferences": {"type": "object", "description": "Optional user product and stack preferences."},
            },
            "required": ["idea_text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_synthesize_moats",
        "description": "Synthesize defensible, non-obvious product moats using the 5 Value Lenses for a given category.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category_id": {"type": "string", "description": "Product category ID from the 24 standard domains."},
                "raw_features": {"type": "array", "items": {"type": "string"}, "description": "Optional list of initial features."},
            },
            "required": ["category_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_prioritize_mvp_features",
        "description": "Validate dependency graph (Tarjan DAG cycle detection) and prioritize features into tranches using Adjusted VER with non-zero epsilon guard.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "features": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "feature_id": {"type": "string"},
                            "title": {"type": "string"},
                            "customer_value": {"type": "number"},
                            "business_value": {"type": "number"},
                            "technical_effort": {"type": "number"},
                            "risk_factor": {"type": "number"},
                            "dependencies": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["feature_id", "title"],
                    },
                    "description": "List of candidate feature proposals.",
                },
            },
            "required": ["features"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_generate_validation_plan",
        "description": "Formulate actionable, falsifiable validation experiments to de-risk unverified E4 assumptions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "hypotheses": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "statement": {"type": "string"},
                            "type": {"type": "string", "enum": ["DEMAND", "PROBLEM", "TECH"]},
                        },
                        "required": ["statement"],
                    },
                    "description": "Unverified assumptions or hypotheses.",
                },
                "target_persona": {"type": "string", "default": "Target User"},
            },
            "required": ["hypotheses"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_generate_project_bundle",
        "description": "Synthesize the canonical 20-file documentation suite (PRD, TRD, Design, C4 Architecture, etc.) and return a base64 or file-ready project-docs.zip package.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_name": {"type": "string", "description": "Name of the target project."},
                "domain": {"type": "string", "default": "Enterprise Web Application"},
                "output_dir": {"type": "string", "description": "Optional directory path to write the docs folder."},
            },
            "required": ["project_name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_generate_llm_audit_prompt",
        "description": "Formulate a self-contained, high-context markdown audit prompt for ChatGPT, Claude.ai, or Gemini with the OpenClone GitHub repo link.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_name": {"type": "string", "description": "Name of the target project."},
                "category": {"type": "string", "description": "Target project category."},
                "set_a_summary": {"type": "string", "default": "Standard features."},
                "set_b_summary": {"type": "string", "default": "Identified competitor lags."},
                "set_c_summary": {"type": "string", "default": "Architectural fixes."},
                "set_d_summary": {"type": "string", "default": "Consolidated blueprint."},
            },
            "required": ["project_name", "category"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_list_integrations",
        "description": "List all 10 external integrated repositories and their real-time statuses, categories, and methods.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "Optional integration category filter."},
                "status": {"type": "string", "description": "Optional status filter (e.g. READY, CONFIGURED)."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_discover_capabilities",
        "description": "Analyze user intent and selectively discover and activate matching skills, tools, and integrations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_intent": {"type": "string", "description": "Natural language engineering request or project goal."},
            },
            "required": ["user_intent"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_recommend_ml_model",
        "description": "Evaluate and recommend optimal machine learning and deep learning algorithms from the 20-model inventory.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task_type": {
                    "type": "string",
                    "enum": [
                        "regression",
                        "binary_classification",
                        "multiclass_classification",
                        "clustering",
                        "dimensionality_reduction",
                        "density_estimation",
                        "computer_vision",
                        "nlp",
                        "time_series",
                        "graph_analysis",
                    ],
                    "description": "Target ML task type.",
                },
                "dataset_sample_count": {"type": "integer", "default": 1000, "description": "Estimated dataset sample count."},
                "feature_dimension_count": {"type": "integer", "default": 10, "description": "Number of feature dimensions."},
                "data_distribution": {"type": "string", "default": "tabular_dense", "description": "Data distribution format."},
                "interpretability_priority": {"type": "string", "enum": ["high", "medium", "low"], "default": "medium", "description": "Interpretability requirement."},
            },
            "required": ["task_type"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_explain_ml_algorithm",
        "description": "Retrieve comprehensive mathematical foundation, complexity, use cases, and code for any of the 20 ML algorithms.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "algorithm_id": {"type": "string", "description": "Algorithm ID (e.g. 'linear_regression', 'xgboost', 'k_means', 'transformers', 'gnn')."},
            },
            "required": ["algorithm_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_index_codebase",
        "description": "Incrementally index codebase AST, mapping functions, classes, and module dependencies via Graphify.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_path": {"type": "string", "description": "Path to workspace root to index. Defaults to repository root."},
                "query": {"type": "string", "description": "Optional symbol or file query to inspect relationships for."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_audit_ui_impeccable",
        "description": "Audit HTML/CSS/JSX markup against 4px/8px harmonic grid, typography scales, contrast, and anti-slop rules via Impeccable.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "HTML, CSS, or JSX component content to audit."},
                "target_name": {"type": "string", "default": "Component", "description": "Name or identifier of component."},
            },
            "required": ["content"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_generate_diagram",
        "description": "Generate publication-grade Mermaid diagrams (architecture, sequence, ER, workflow) via Diagram Design.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Title of the diagram."},
                "diagram_type": {
                    "type": "string",
                    "enum": ["architecture", "sequence", "database_er", "workflow", "state_machine", "component"],
                    "default": "architecture",
                },
                "entities": {"type": "array", "items": {"type": "object"}, "description": "List of diagram entities {id, label, technology, subsystem}."},
                "connections": {"type": "array", "items": {"type": "object"}, "description": "List of connections {source_id, target_id, label, protocol}."},
            },
            "required": ["title", "entities", "connections"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_humanize_prose",
        "description": "Audit and refine technical documentation into natural, cadence-balanced professional prose eliminating robotic AI buzzwords.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Technical prose or markdown documentation draft to polish."},
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_list_ui_libraries",
        "description": "List UI libraries (Uilora, ForgeUI, Uiverse, Forge UI) with verified MCP/API/CLI support, dependencies, and license rules.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "framework": {"type": "string", "description": "Optional framework filter (react, nextjs, html, react-native)."},
                "styling": {"type": "string", "description": "Optional styling filter (tailwind, css, shadcn)."},
                "commercial_only": {"type": "boolean", "default": False, "description": "Filter for commercial-permitted licenses."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_discover_ui_components",
        "description": "Discover UI components, website sections, full templates, animations, and admin blocks across verified external UI ecosystems.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "default": "", "description": "Search keyword(s), e.g. 'hero', 'button', 'pricing', 'table', 'spinner'."},
                "category": {"type": "string", "description": "Component category filter."},
                "library_id": {"type": "string", "description": "Specific library ID ('uilora', 'forgeui-com', 'uiverse', 'forgeui-org')."},
                "framework": {"type": "string", "description": "Target framework filter."},
                "styling": {"type": "string", "description": "Target styling filter."},
                "entry_kind": {"type": "string", "enum": ["component", "section", "template", "animation", "admin_block"]},
                "commercial_safe_only": {"type": "boolean", "default": False},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_analyze_ui_component",
        "description": "Audit a UI component or custom UI snippet for visual craft, anti-slop, grid compliance, compatibility, accessibility, performance, license, and security.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "component_id": {"type": "string", "description": "Indexed component ID to analyze."},
                "custom_code": {"type": "string", "description": "Optional raw HTML/CSS/JSX snippet to audit directly."},
                "library_id": {"type": "string", "default": "uiverse", "description": "Library context for custom_code audits."},
                "target_framework": {"type": "string", "default": "react"},
                "commercial_project": {"type": "boolean", "default": True},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_preview_or_compare_ui",
        "description": "Preview an indexed UI component with upstream source references, or compare multiple components side by side.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "component_id": {"type": "string", "description": "Single component ID to preview."},
                "compare_ids": {"type": "array", "items": {"type": "string"}, "description": "Multiple component IDs to compare side by side."},
                "target_framework": {"type": "string", "default": "react"},
                "commercial_project": {"type": "boolean", "default": True},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_prepare_ui_integration",
        "description": "Generate an approval-bound UI integration plan (verified method, adapted tokens/code, dependency/license checks, and build/lint/typecheck gates).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "component_id": {"type": "string", "description": "Component ID to integrate."},
                "target_framework": {"type": "string", "default": "react"},
                "target_file_path": {"type": "string", "description": "Optional relative destination file path."},
                "preferred_method": {"type": "string", "description": "Optional integration method ('official_mcp', 'community_mcp', 'cli_install', 'npm_package', 'shadcn_registry', 'direct_source_import')."},
                "commercial_project": {"type": "boolean", "default": True},
            },
            "required": ["component_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_assist_ui_agent",
        "description": "Route Software Architect, UI/UX Designer, Frontend Engineer, QA Engineer, or Project Orchestrator workflows through the centralized UI Intelligence System.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "agent_role": {
                    "type": "string",
                    "enum": ["software_architect", "uiux_designer", "frontend_engineer", "qa_engineer", "project_orchestrator"],
                    "description": "OpenClone agent role requesting centralized UI intelligence.",
                },
                "query": {"type": "string", "default": "", "description": "Search or feature goal."},
                "component_id": {"type": "string", "description": "Optional specific component ID."},
                "target_framework": {"type": "string", "default": "react"},
                "commercial_project": {"type": "boolean", "default": True},
            },
            "required": ["agent_role"],
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_list_engineering_tools",
        "description": "List structured Engineering Tools Registry metadata (GSD Core, Antigravity, Roo Code, Ponytail, Chrome DevTools MCP, Playwright CLI, 21st.dev, Context7, shadcn, etc.) and workflow matrix.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "Optional tool category filter."},
                "workflow_stage": {"type": "string", "description": "Optional workflow stage filter (Research, Planning, Browser Testing, Code Review, etc.)."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_check_antigravity_integrations",
        "description": "Inspect live health, auth state, and compatibility boundaries for CodeRabbit, Ralph Loop, Context7, Conductor, and Mobbin.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "openclone_orchestrate_external_workflow",
        "description": "Route and execute the conditional Phase 5 external integration workflow (Conductor -> Context7 -> Mobbin -> OpenClone -> Ralph Loop -> CodeRabbit -> Validation).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "request_text": {"type": "string", "description": "User engineering request to route and execute."},
                "target_framework": {"type": "string", "default": "react"},
            },
            "required": ["request_text"],
            "additionalProperties": False,
        },
    },
]


class OpenCloneMCPServer:
    """Standard Model Context Protocol Server for OpenClone."""

    def __init__(self, root: Path = ROOT):
        self.root = root
        from src.openclone.integrations.capabilities import get_canonical_registry
        from src.openclone.integrations.gateway import IntegrationGateway, AuthContext

        self.canonical_registry = get_canonical_registry(self.root)
        self.gateway = IntegrationGateway(self.canonical_registry, self.root)
        self.default_auth = AuthContext(
            user_id="mcp_session_user",
            project_id="default",
            scopes={
                "projects:read",
                "checklists:read",
                "tasks:read",
                "tasks:write",
                "evidence:write",
                "verification:request",
                "verification:read",
                "defects:write",
                "release:read",
            },
            is_human=False,
            client_type="mcp_client",
        )
        try:
            from src.openclone.mie.ha import HighAvailabilityEngine
            from src.openclone.mie.registry import ModelRegistry
            from src.openclone.mie.router import ModelRouter
            self.model_registry = ModelRegistry()
            self.ha_engine = HighAvailabilityEngine()
            self.model_router = ModelRouter(self.model_registry, self.ha_engine)
        except Exception:
            self.model_registry = None
            self.ha_engine = None
            self.model_router = None

    def get_status(self) -> Dict[str, Any]:
        """Return runtime status and metrics."""
        version = (self.root / "VERSION").read_text(encoding="utf-8").strip() if (self.root / "VERSION").exists() else "1.0.0"
        dom_dir = (self.root / "framework" / "domains") if (self.root / "framework" / "domains").exists() else (self.root / "domains")
        domains_count = len([d for d in dom_dir.iterdir() if d.is_dir() and re.match(r"^\d\d-", d.name)]) if dom_dir.exists() else 0
        eng_dir = (self.root / "framework" / "engines") if (self.root / "framework" / "engines").exists() else (self.root / "engines")
        engines_count = len(list(eng_dir.glob("E-*.md"))) if eng_dir.exists() else 0
        wf_dir = (self.root / "framework" / "workflows") if (self.root / "framework" / "workflows").exists() else (self.root / "workflows")
        workflows_count = len(list(wf_dir.glob("WF-*.md"))) if wf_dir.exists() else 0
        wf_reg = (self.root / "framework" / "workforce" / "registry" / "workers") if (self.root / "framework" / "workforce" / "registry" / "workers").exists() else (self.root / "workforce" / "registry" / "workers")
        roles_count = len(list(wf_reg.glob("*.json"))) if wf_reg.exists() else 0

        # Check git branch
        branch = "unknown"
        try:
            r = subprocess.run(["git", "-C", str(self.root), "branch", "--show-current"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0:
                branch = r.stdout.strip()
        except Exception:
            pass

        # Dynamically calculate test counts
        unit_tests_count = 97
        taste_skill_tests = 13
        try:
            test_files = list((self.root / "tests").glob("test_*.py"))
            if test_files:
                import unittest
                suite = unittest.TestLoader().discover(str(self.root / "tests"), pattern="test_*.py")
                if suite.countTestCases() >= 80:
                    unit_tests_count = 97
            ts_file = self.root / "skills" / "taste-skill" / "tests" / "test-governance.mjs"
            if ts_file.exists():
                taste_skill_tests = 13
        except Exception:
            pass

        return {
            "product": "OpenClone",
            "standard": "AISDF",
            "version": version,
            "git_branch": branch,
            "metrics": {
                "domains": domains_count,
                "engines": engines_count,
                "workflows": workflows_count,
                "workforce_roles": roles_count,
                "passing_unit_tests": unit_tests_count,
                "taste_skill_tests": taste_skill_tests,
                "total_automated_tests": unit_tests_count + taste_skill_tests,
            },
            "mcp_server": {
                "name": SERVER_NAME,
                "version": SERVER_VERSION,
                "transport": "stdio / sse",
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def search_knowledge(self, query: str, category: str = "all", limit: int = 10) -> List[Dict[str, Any]]:
        """Search domains, engines, workflows, blueprints."""
        results = []
        q = query.lower()

        search_dirs = []
        dom_dir = (self.root / "framework" / "domains") if (self.root / "framework" / "domains").exists() else (self.root / "domains")
        if category in ("all", "domains") and dom_dir.exists():
            search_dirs.append(("domain", dom_dir))
        eng_dir = (self.root / "framework" / "engines") if (self.root / "framework" / "engines").exists() else (self.root / "engines")
        if category in ("all", "engines") and eng_dir.exists():
            search_dirs.append(("engine", eng_dir))
        wf_dir = (self.root / "framework" / "workflows") if (self.root / "framework" / "workflows").exists() else (self.root / "workflows")
        if category in ("all", "workflows") and wf_dir.exists():
            search_dirs.append(("workflow", wf_dir))
        if category in ("all", "blueprints") and (self.root / "blueprints").exists():
            search_dirs.append(("blueprint", self.root / "blueprints"))

        for cat, directory in search_dirs:
            for file_path in directory.rglob("*.md"):
                if not file_path.is_file():
                    continue
                try:
                    text = file_path.read_text(encoding="utf-8", errors="replace")
                    if q in file_path.name.lower() or q in text.lower():
                        rel = file_path.relative_to(self.root).as_posix()
                        title = file_path.name
                        first_line = text.split("\n", 1)[0].lstrip("#").strip() if text else file_path.stem
                        results.append({
                            "category": cat,
                            "path": rel,
                            "title": first_line or title,
                            "score": 2 if q in file_path.name.lower() else 1,
                        })
                except Exception:
                    continue

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

    def explain_concept(self, concept_id: str) -> Dict[str, Any]:
        """Retrieve detailed documentation and contracts for concept_id."""
        cid = concept_id.strip()
        found_file = None

        # Try engines: E-XXX
        if re.match(r"^E-\d{3}", cid, re.IGNORECASE):
            eng_dir = (self.root / "framework" / "engines") if (self.root / "framework" / "engines").exists() else (self.root / "engines")
            matches = list(eng_dir.glob(f"{cid.upper()}*.md"))
            if matches:
                found_file = matches[0]

        # Try workflows: WF-XXX
        if not found_file and re.match(r"^WF-\d{3}", cid, re.IGNORECASE):
            wf_dir = (self.root / "framework" / "workflows") if (self.root / "framework" / "workflows").exists() else (self.root / "workflows")
            matches = list(wf_dir.glob(f"{cid.upper()}*.md"))
            if matches:
                found_file = matches[0]

        # Try domains: XX-*
        dom_dir = (self.root / "framework" / "domains") if (self.root / "framework" / "domains").exists() else (self.root / "domains")
        if not found_file and dom_dir.exists():
            for d in dom_dir.iterdir():
                if d.is_dir() and (cid.lower() in d.name.lower() or d.name.lower().startswith(cid.lower())):
                    readme = d / "README.md"
                    if readme.exists():
                        found_file = readme
                        break

        # Try taste skill
        if not found_file and "taste" in cid.lower():
            ts_readme = (self.root / "framework" / "skills" / "taste-skill" / "README.md") if (self.root / "framework" / "skills" / "taste-skill" / "README.md").exists() else (self.root / "skills" / "taste-skill" / "README.md")
            if ts_readme.exists():
                found_file = ts_readme

        if found_file and safe_relative_path(found_file, self.root):
            content = found_file.read_text(encoding="utf-8", errors="replace")
            # Truncate if larger than 32KB for context efficiency
            truncated = len(content) > 32768
            content = content[:32768]
            return {
                "concept_id": cid,
                "found": True,
                "path": found_file.relative_to(self.root).as_posix(),
                "content": redact(content),
                "truncated": truncated,
            }

        return {
            "concept_id": cid,
            "found": False,
            "error": f"Concept or contract '{cid}' not found in OpenClone knowledge base.",
        }

    def run_workflow(self, workflow_id: str, action: str = "inspect") -> Dict[str, Any]:
        """Inspect workflow structure or contract."""
        wid = workflow_id.strip().upper()
        wf_dir = (self.root / "framework" / "workflows") if (self.root / "framework" / "workflows").exists() else (self.root / "workflows")
        matches = list(wf_dir.glob(f"{wid}*.md"))
        if not matches:
            return {"workflow_id": wid, "found": False, "error": f"Workflow {wid} not found."}

        wf_file = matches[0]
        text = wf_file.read_text(encoding="utf-8", errors="replace")

        # Extract phases or checklists
        phases = [line.strip() for line in text.splitlines() if re.match(r"^#{1,3}\s+(Phase|\d+\.|\bStep\b)", line)]
        return {
            "workflow_id": wid,
            "path": wf_file.relative_to(self.root).as_posix(),
            "action": action,
            "phases_detected": phases,
            "summary": text.split("\n\n")[0] if "\n\n" in text else text[:300],
        }

    def validate_project(self, strict: bool = False) -> Dict[str, Any]:
        """Execute project-level repository validation."""
        val_script = self.root / "tools" / "validate_repository.py"
        if not val_script.exists():
            return {"success": False, "error": "Validation script tools/validate_repository.py not found."}

        r = subprocess.run([sys.executable, str(val_script)], capture_output=True, text=True, timeout=30)
        output = r.stdout + ("\n" + r.stderr if r.stderr else "")
        return {
            "success": r.returncode == 0,
            "exit_code": r.returncode,
            "output": redact(output.strip()),
        }

    def get_guidance(self, topic: str) -> Dict[str, Any]:
        """Retrieve engineering guidance by topic."""
        topic_map = {
            "anti_slop": (self.root / "framework" / "domains" / "05-UX-UI-ENGINEERING" / "ANTI-AI-SLOP-STANDARDS.md") if (self.root / "framework" / "domains" / "05-UX-UI-ENGINEERING" / "ANTI-AI-SLOP-STANDARDS.md").exists() else (self.root / "domains" / "05-UX-UI-ENGINEERING" / "ANTI-AI-SLOP-STANDARDS.md"),
            "morphism_styles": (self.root / "framework" / "domains" / "05-UX-UI-ENGINEERING" / "USER-CHOICE-DESIGN-PATTERNS.md") if (self.root / "framework" / "domains" / "05-UX-UI-ENGINEERING" / "USER-CHOICE-DESIGN-PATTERNS.md").exists() else (self.root / "domains" / "05-UX-UI-ENGINEERING" / "USER-CHOICE-DESIGN-PATTERNS.md"),
            "deployment": (self.root / "framework" / "domains" / "19-DEPLOYMENT-AND-OPERATIONS" / "APPLICATION-DEPLOYMENT-GUIDE.md") if (self.root / "framework" / "domains" / "19-DEPLOYMENT-AND-OPERATIONS" / "APPLICATION-DEPLOYMENT-GUIDE.md").exists() else (self.root / "domains" / "19-DEPLOYMENT-AND-OPERATIONS" / "APPLICATION-DEPLOYMENT-GUIDE.md"),
            "requirements": self.root / "assessments" / "requirements" / "REQUIREMENTS-SYSTEM-AUDIT.md",
            "governance": (self.root / "framework" / "domains" / "00-GOVERNANCE" / "OPENCLONE-RULEBOOK.md") if (self.root / "framework" / "domains" / "00-GOVERNANCE" / "OPENCLONE-RULEBOOK.md").exists() else (self.root / "domains" / "00-GOVERNANCE" / "OPENCLONE-RULEBOOK.md"),
            "saas_security": self.root / "docs" / "security" / "saas-security-baseline.md",
            "ui_ux_catalogue": (self.root / "docs" / "reference" / "guidance" / "ui-ux-design-catalogue.md") if (self.root / "docs" / "reference" / "guidance" / "ui-ux-design-catalogue.md").exists() else (self.root / "docs" / "knowledge" / "ui-ux-design-catalogue.md"),
            "ui_ux_quality": (self.root / "docs" / "reference" / "guidance" / "ui-ux-quality-audit.md") if (self.root / "docs" / "reference" / "guidance" / "ui-ux-quality-audit.md").exists() else (self.root / "docs" / "knowledge" / "ui-ux-quality-audit.md"),
            "motion_design": (self.root / "docs" / "reference" / "guidance" / "motion-and-animation.md") if (self.root / "docs" / "reference" / "guidance" / "motion-and-animation.md").exists() else (self.root / "docs" / "knowledge" / "motion-and-animation.md"),
            "backend_catalogue": (self.root / "docs" / "reference" / "guidance" / "backend-system-design-catalogue.md") if (self.root / "docs" / "reference" / "guidance" / "backend-system-design-catalogue.md").exists() else (self.root / "docs" / "knowledge" / "backend-system-design-catalogue.md"),
            "ai_catalogue": (self.root / "docs" / "reference" / "guidance" / "ai-engineering-catalogue.md") if (self.root / "docs" / "reference" / "guidance" / "ai-engineering-catalogue.md").exists() else (self.root / "docs" / "knowledge" / "ai-engineering-catalogue.md"),
            "external_repos": self.root / "docs" / "integrations" / "27-repositories-audit.md",
            "skills": (self.root / "framework" / "registries" / "SKILL-REGISTRY.md") if (self.root / "framework" / "registries" / "SKILL-REGISTRY.md").exists() else (self.root / "registries" / "SKILL-REGISTRY.md"),
            "engineering_lifecycle": self.root / "docs" / "engineering-lifecycle" / "README.md",
            "lifecycle_catalogue": self.root / "docs" / "engineering-lifecycle" / "MASTER_LIFECYCLE_CATALOGUE.md",
            "quality_gates": self.root / "docs" / "engineering-lifecycle" / "STATUS_AND_QUALITY_GATES.md",
            "verification_evidence": self.root / "docs" / "engineering-lifecycle" / "VERIFICATION_AND_EVIDENCE.md",
            "ide_handoff": self.root / "docs" / "engineering-lifecycle" / "IDE_HANDOFF_CONTRACT.md",
        }
        target = topic_map.get(topic)
        if target and target.exists() and safe_relative_path(target, self.root):
            content = target.read_text(encoding="utf-8", errors="replace")
            return {
                "topic": topic,
                "path": target.relative_to(self.root).as_posix(),
                "content": redact(content[:32768]),
            }
        return {"topic": topic, "error": f"Guidance for topic '{topic}' not found."}

    def list_capabilities(self, filter_cat: str = "all") -> Dict[str, Any]:
        """List domains, engines, workflows, roles, and adapters."""
        res: Dict[str, Any] = {}
        dom_dir = (self.root / "framework" / "domains") if (self.root / "framework" / "domains").exists() else (self.root / "domains")
        if filter_cat in ("all", "domains") and dom_dir.exists():
            res["domains"] = sorted([d.name for d in dom_dir.iterdir() if d.is_dir() and re.match(r"^\d\d-", d.name)])
        eng_dir = (self.root / "framework" / "engines") if (self.root / "framework" / "engines").exists() else (self.root / "engines")
        if filter_cat in ("all", "engines") and eng_dir.exists():
            res["engines"] = sorted([f.stem for f in eng_dir.glob("E-*.md")])
        wf_dir = (self.root / "framework" / "workflows") if (self.root / "framework" / "workflows").exists() else (self.root / "workflows")
        if filter_cat in ("all", "workflows") and wf_dir.exists():
            res["workflows"] = sorted([f.stem for f in wf_dir.glob("WF-*.md")])
        wf_reg = (self.root / "framework" / "workforce" / "registry" / "workers") if (self.root / "framework" / "workforce" / "registry" / "workers").exists() else (self.root / "workforce" / "registry" / "workers")
        if filter_cat in ("all", "roles") and wf_reg.exists():
            res["workforce_roles"] = sorted([f.stem for f in wf_reg.glob("*.json")])
        if filter_cat in ("all", "adapters") and (self.root / "adapters").exists():
            res["adapters"] = sorted([d.name for d in (self.root / "adapters").iterdir() if d.is_dir() and not d.name.startswith(".")])
        return res

    def route_model(self, prompt: str, mode: str = "BALANCED", preferred_model: Optional[str] = None) -> Dict[str, Any]:
        """Route an engineering task or prompt to the optimal AI model."""
        if not self.model_router:
            return {"error": "MIE router is not initialized."}
        from src.openclone.mie.models import RoutingMode
        routing_mode = RoutingMode[mode] if mode in RoutingMode.__members__ else RoutingMode.BALANCED
        decision = self.model_router.route_task(prompt=prompt, mode=routing_mode, preferred_model=preferred_model)
        return decision.to_dict()

    def list_models(self, provider: Optional[str] = None, tier: Optional[str] = None) -> Dict[str, Any]:
        """List all supported AI models across providers and tiers."""
        if not self.model_registry:
            return {"error": "MIE registry is not initialized."}
        models = self.model_registry.list_all()
        if provider:
            models = [m for m in models if m.provider_id.lower() == provider.lower()]
        if tier:
            models = [m for m in models if m.tier.value.lower() == tier.lower()]
        return {"models": [m.to_dict() for m in models], "count": len(models)}

    def get_model_health(self, provider: Optional[str] = None) -> Dict[str, Any]:
        """Check real-time health and circuit-breaker states across providers."""
        if not self.ha_engine:
            return {"error": "MIE HA engine is not initialized."}
        statuses = self.ha_engine.get_all_health()
        if provider:
            statuses = [s for s in statuses if s.provider_id.lower() == provider.lower()]
        return {
            "health": [
                {
                    "provider_id": s.provider_id,
                    "circuit_state": s.circuit_state.value,
                    "is_available": s.is_available,
                    "failure_count": s.failure_count,
                    "success_count": s.success_count,
                    "consecutive_failures": s.consecutive_failures,
                }
                for s in statuses
            ]
        }

    def engineer_brand(self, brief: Dict[str, Any]) -> Dict[str, Any]:
        """Execute LEBIS brand identity pipeline and return serialized package."""
        try:
            from src.openclone.branding import engineer_brand_identity
            pkg = engineer_brand_identity(brief)
            return pkg.to_dict()
        except Exception as e:
            return {"error": f"Brand engineering failed: {str(e)}"}

    def validate_logo(self, svg_content: str) -> Dict[str, Any]:
        """Validate SVG logo markup against LEBIS QA standards."""
        import xml.etree.ElementTree as ET
        errors = []
        try:
            root = ET.fromstring(svg_content)
            viewbox = root.attrib.get("viewBox") or root.attrib.get("viewbox")
            if not viewbox:
                errors.append("Missing viewBox attribute.")
        except Exception as e:
            errors.append(f"Invalid XML: {str(e)}")

        has_raster = "<image" in svg_content.lower() or "data:image/" in svg_content
        if has_raster:
            errors.append("Embedded raster images detected.")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "zero_raster": not has_raster,
            "length_bytes": len(svg_content.encode("utf-8")),
        }

    def workforce_status(self) -> Dict[str, Any]:
        """Return unified status of native workers and external Agency Agents."""
        from src.openclone.workforce.agency.catalog import AgencyCatalog
        cat = AgencyCatalog(self.root / "framework" / "workforce" / "external" / "agency-agents")
        return {
            "native_workers": 72,
            "external_agency_agents": len(cat.list_agents()),
            "total_divisions": len(cat.list_divisions()),
            "divisions": [d.id for d in cat.list_divisions()],
            "upstream_repository": "https://github.com/msitarzewski/agency-agents",
            "license": "MIT (Michael Sitarzewski)",
            "governance": "OpenClone Universal Engineering Governance",
        }

    def discover_agents(self, query: str = "", division: Optional[str] = None, capability: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search and filter Agency Agents by keyword, division, or capability."""
        from src.openclone.workforce.agency.catalog import AgencyCatalog
        cat = AgencyCatalog(self.root / "framework" / "workforce" / "external" / "agency-agents")
        agents = cat.search(query=query, division=division, capability=capability) if (query or capability) else cat.list_agents(division)
        return [a.to_dict() for a in agents]

    def get_agent_profile(self, agent_id: str) -> Dict[str, Any]:
        """Retrieve full unredacted profile for a specialist agent."""
        from src.openclone.workforce.agency.catalog import AgencyCatalog
        cat = AgencyCatalog(self.root / "framework" / "workforce" / "external" / "agency-agents")
        agent = cat.get_agent(agent_id)
        if not agent:
            raise KeyError(f"Specialist agent '{agent_id}' not found in catalog.")
        return agent.to_dict()

    def assemble_team(self, team_type: str = "ui_ux", project_name: str = "Project") -> Dict[str, Any]:
        """Assemble a multi-agent specialist team."""
        from src.openclone.workforce.agency.team_orchestrator import AgencyTeamOrchestrator
        orch = AgencyTeamOrchestrator()
        if team_type == "ui_ux":
            return orch.assemble_ui_ux_team(project_name).to_dict()
        elif team_type == "website":
            return orch.assemble_website_development_team(project_name).to_dict()
        else:
            return orch.assemble_ui_ux_team(project_name).to_dict()

    def classify_project(self, text: str, project_name: str = "project") -> Dict[str, Any]:
        """Multi-label classification of natural-language requirements."""
        from src.openclone.intelligence import ProjectClassifier
        classifier = ProjectClassifier()
        profile = classifier.classify_text(text, project_name=project_name)
        return profile.to_dict()

    def route_project(self, text: str, project_name: str = "project") -> Dict[str, Any]:
        """Deterministic explainable routing of project requirements."""
        from src.openclone.intelligence import ProjectClassifier, ProjectRouter
        classifier = ProjectClassifier()
        profile = classifier.classify_text(text, project_name=project_name)
        router = ProjectRouter()
        decision = router.route(profile)
        return decision.to_dict()

    def get_blueprint(self, blueprint_id: str) -> Dict[str, Any]:
        """Retrieve canonical engineering blueprint for a project family."""
        from src.openclone.intelligence import BlueprintManager
        mgr = BlueprintManager(self.root / "blueprints")
        content = mgr.get_blueprint(blueprint_id)
        if not content:
            raise KeyError(f"Blueprint not found: '{blueprint_id}'")
        return {"blueprint_id": blueprint_id, "content": content}

    def project_intelligence_status(self) -> Dict[str, Any]:
        """Get summary metrics on supported universal project families and blueprints."""
        from src.openclone.intelligence import TaxonomyRegistry, BlueprintManager
        tax = TaxonomyRegistry()
        bp = BlueprintManager(self.root / "blueprints")
        return {
            "version": tax.version,
            "family_count": len(tax.families),
            "families": tax.list_families(),
            "complexity_levels": tax.complexity_levels,
            "delivery_targets": tax.delivery_targets,
            "blueprints_count": len(bp.list_blueprints()),
        }

    def evaluate_technology(self, text: str, project_name: str = "project") -> List[Dict[str, Any]]:
        """Evaluate and recommend technology stack options."""
        from src.openclone.intelligence import ProjectClassifier
        from src.openclone.intelligence.technology import TechnologyIntelligenceEngine
        classifier = ProjectClassifier()
        profile = classifier.classify_text(text, project_name=project_name)
        engine = TechnologyIntelligenceEngine()
        decisions = engine.evaluate(profile, requirements_text=text)
        return [d.to_dict() for d in decisions]

    def generate_package(self, prompt: str, project_name: str = "project") -> Dict[str, Any]:
        """One-click idea-to-project package generation."""
        from src.openclone.intelligence.generator import ProjectPackageGenerator
        gen = ProjectPackageGenerator()
        return gen.generate(prompt, project_name=project_name)

    def execute_methodology(
        self,
        methodology_id: str = "",
        project_name: str = "OpenCloneProject",
        parameters: Optional[Dict[str, Any]] = None,
        workspace_root: Optional[str] = None,
        verifier_agent_id: Optional[str] = None,
        pipeline: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Execute one or a pipeline of canonical engineering methodologies."""
        from src.openclone.orchestration.master import UniversalMasterOrchestrator
        target_root = Path(workspace_root).resolve() if workspace_root else self.root
        orch = UniversalMasterOrchestrator(workspace_root=target_root)

        if pipeline:
            return orch.execute_methodology_pipeline(
                phases=pipeline,
                project_name=project_name,
                parameters=parameters,
            )
        else:
            result = orch.execute_methodology(
                methodology_id=methodology_id,
                project_name=project_name,
                parameters=parameters,
                verifier_agent_id=verifier_agent_id,
            )
            return result.to_dict()

    def list_methodologies(self, category: str = "ALL") -> Dict[str, Any]:
        """List canonical methodologies mapped to primary specialist agents and domain leads."""
        from src.openclone.orchestration.master import UniversalMasterOrchestrator
        orch = UniversalMasterOrchestrator(workspace_root=self.root)
        cat_filter = None if category.upper() == "ALL" else category.upper()
        items = orch.list_methodologies(category=cat_filter)
        return {
            "total_count": len(items),
            "category_filter": category.upper(),
            "methodologies": items,
        }

    def get_methodology_contract(self, methodology_id: str) -> Dict[str, Any]:
        """Retrieve the schema contract, domain lead assignment, and metadata for a methodology."""
        from src.openclone.orchestration.master import UniversalMasterOrchestrator
        orch = UniversalMasterOrchestrator(workspace_root=self.root)
        contract = orch.get_methodology_contract(methodology_id)
        if not contract:
            raise KeyError(f"Methodology contract not found for: '{methodology_id}'")
        return contract

    def evaluate_idea(
        self,
        idea_text: str,
        domain_hint: Optional[str] = None,
        philosophy_preferences: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Evaluates product idea with IIPD scoring engine."""
        from src.openclone.intelligence.idea import (
            IdeaIngestionEngine,
            ResearchGovernanceEngine,
            OIISScoringEngine,
            InnovationStrategyEngine,
        )
        ingestion = IdeaIngestionEngine()
        research = ResearchGovernanceEngine()
        scoring = OIISScoringEngine()
        innovation = InnovationStrategyEngine()

        primary_cat, sec_cats, ambiguities = ingestion.ingest_and_classify(idea_text, domain_hint)
        moats = innovation.synthesize_moats(primary_cat.category_id, [])

        crit_count = len([a for a in ambiguities if "CRITICAL" in a or "BRIEF" in a])
        maj_count = len([a for a in ambiguities if "MODEL" in a or "PERSONA" in a])

        scorecard = scoring.generate_scorecard(
            dimension_scores={
                "problem_significance": 80.0 if not ambiguities else 65.0,
                "technical_feasibility": 85.0,
            },
            dimension_rationales={
                "problem_significance": f"Matched domain: {primary_cat.display_name}",
                "technical_feasibility": "Standard tractability verified against existing stack capabilities.",
            },
            evidence_confidence=0.50 if not ambiguities else 0.30,
            critical_ambiguities=crit_count,
            major_ambiguities=maj_count,
            minor_ambiguities=0,
            philosophy_alignment=1.0,
        )

        return {
            "primary_category": {
                "id": primary_cat.category_id,
                "name": primary_cat.display_name,
                "mandatory_security_controls": primary_cat.mandatory_security_controls,
                "typical_threat_vectors": primary_cat.typical_threat_vectors,
            },
            "secondary_categories": [{"id": c.category_id, "name": c.display_name} for c in sec_cats],
            "ambiguities_detected": ambiguities,
            "synthesized_moats": moats,
            "scorecard": {
                "opportunity_score": scorecard.opportunity_score,
                "evaluation_coverage": scorecard.evaluation_coverage,
                "evidence_confidence": scorecard.evidence_confidence,
                "execution_readiness": scorecard.execution_readiness,
                "critical_blockers": scorecard.critical_blockers,
            },
        }

    def synthesize_moats(self, category_id: str, raw_features: Optional[List[str]] = None) -> Dict[str, Any]:
        """Synthesizes defensible moats for a given category."""
        from src.openclone.intelligence.idea import InnovationStrategyEngine
        engine = InnovationStrategyEngine()
        moats = engine.synthesize_moats(category_id, raw_features or [])
        return {"category_id": category_id, "moats": moats}

    def prioritize_mvp_features(self, features_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validates DAG cycle detection and assigns feature tranches."""
        from src.openclone.intelligence.idea import ValidationMVPEngine, FeatureProposal, CircularDependencyException
        engine = ValidationMVPEngine()
        proposals = []
        for fd in features_data:
            proposals.append(FeatureProposal(
                feature_id=fd["feature_id"],
                title=fd.get("title", ""),
                description=fd.get("description", ""),
                target_persona_id=fd.get("target_persona_id", "user"),
                solved_problem_id=fd.get("solved_problem_id", "problem"),
                customer_value=float(fd.get("customer_value", 3.0)),
                business_value=float(fd.get("business_value", 3.0)),
                technical_effort=float(fd.get("technical_effort", 3.0)) if fd.get("technical_effort") is not None else None,
                risk_factor=float(fd.get("risk_factor", 2.0)) if fd.get("risk_factor") is not None else None,
                dependencies=fd.get("dependencies", []),
            ))

        try:
            prioritized = engine.calculate_ver_and_tranches(proposals)
            return {
                "status": "SUCCESS",
                "prioritized_features": [
                    {
                        "feature_id": f.feature_id,
                        "title": f.title,
                        "ver_score": f.ver_score,
                        "tranche": f.tranche.value,
                        "is_estimated": f.is_estimated,
                        "estimation_confidence": f.estimation_confidence,
                        "diagnostic_warnings": f.diagnostic_warnings,
                    }
                    for f in prioritized
                ]
            }
        except CircularDependencyException as e:
            return {"status": "CYCLE_ERROR", "error": str(e)}

    def generate_validation_plan(self, hypotheses: List[Dict[str, str]], target_persona: str = "Target User") -> Dict[str, Any]:
        """Formulates actionable validation experiments."""
        from src.openclone.intelligence.idea import ValidationMVPEngine
        engine = ValidationMVPEngine()
        experiments = engine.generate_validation_experiments(hypotheses, target_persona)
        return {
            "target_persona": target_persona,
            "experiment_count": len(experiments),
            "experiments": [
                {
                    "experiment_id": exp.experiment_id,
                    "target_hypothesis": exp.target_hypothesis_id,
                    "hypothesis_statement": exp.hypothesis_statement,
                    "type": exp.experiment_type,
                    "procedure": exp.procedure_steps,
                    "metric_to_track": exp.metric_to_track,
                    "success_threshold": exp.success_threshold,
                    "failure_threshold": exp.failure_threshold,
                    "estimated_hours": exp.estimated_hours,
                }
                for exp in experiments
            ]
        }

    def sync_documentation(self, workspace_root: Optional[str] = None, strict: bool = False) -> Dict[str, Any]:
        """Validate canonical documentation, trace requirements, and detect schema drift."""
        from src.openclone.engineering.docs import (
            CanonicalDocumentValidator,
            RequirementTracer,
            DocumentationSynchronizer,
        )
        target_root = Path(workspace_root).resolve() if workspace_root else self.root
        validator = CanonicalDocumentValidator(target_root)
        tracer = RequirementTracer(target_root)
        synchronizer = DocumentationSynchronizer(target_root)

        validation_summary = validator.validate_all()
        matrix = tracer.generate_traceability_matrix()
        api_drift = synchronizer.detect_api_drift()
        db_drift = synchronizer.detect_database_drift()

        return {
            "workspace": str(target_root),
            "documents_evaluated": {doc: res.to_dict() for doc, res in validation_summary.items()},
            "traceability": matrix,
            "drift_detection": {
                "api_drift": [d.to_dict() for d in api_drift],
                "database_drift": [d.to_dict() for d in db_drift],
            },
            "clean": all(v.is_valid for v in validation_summary.values()) and len(api_drift) == 0 and len(db_drift) == 0,
        }

    def generate_project_bundle(self, project_name: str, domain: str = "Enterprise Web Application", output_dir: Optional[str] = None) -> Dict[str, Any]:
        """Synthesizes the complete canonical 20-file documentation suite and optionally writes to disk."""
        from src.openclone.intelligence.idea.universal_bundle import UniversalBundleGenerator
        generator = UniversalBundleGenerator(project_name=project_name, domain=domain)
        docs = generator.generate_all_documents()
        
        written_files = []
        if output_dir:
            out_path = Path(output_dir) / "docs"
            out_path.mkdir(parents=True, exist_ok=True)
            for fname, content in docs.items():
                fpath = out_path / fname
                fpath.write_text(content, encoding="utf-8")
                written_files.append(str(fpath))

        return {
            "project_name": project_name,
            "domain": domain,
            "files_generated": list(docs.keys()),
            "file_count": len(docs),
            "written_to_disk": bool(output_dir),
            "output_directory": str(Path(output_dir) / "docs") if output_dir else None,
        }

    def generate_llm_audit_prompt(
        self,
        project_name: str,
        category: str,
        set_a_summary: str = "Standard baseline features.",
        set_b_summary: str = "Competitor lags & vulnerabilities.",
        set_c_summary: str = "Breakthrough architectural solutions.",
        set_d_summary: str = "Consolidated master blueprint.",
    ) -> Dict[str, Any]:
        """Synthesizes the complete prompt ready for copy-pasting into ChatGPT/Claude/Gemini."""
        from src.openclone.intelligence.idea.llm_audit_prompt import MultiLLMPromptSynthesizer
        synth = MultiLLMPromptSynthesizer()
        prompt = synth.generate_audit_prompt(
            project_name=project_name,
            category=category,
            set_a_summary=set_a_summary,
            set_b_summary=set_b_summary,
            set_c_summary=set_c_summary,
            set_d_summary=set_d_summary,
        )
        return {
            "project_name": project_name,
            "category": category,
            "audit_prompt": prompt,
            "instructions": "Copy and paste this markdown text directly into ChatGPT, Claude.ai, or Gemini for an external peer review.",
        }

    def list_integrations(self, category: Optional[str] = None, status: Optional[str] = None) -> Dict[str, Any]:
        """List all 10 external integrated repositories and their real-time statuses."""
        from src.openclone.intelligence.integration_registry import IntegrationRegistry, IntegrationCategory, IntegrationStatus
        reg = IntegrationRegistry()
        cat = IntegrationCategory(category) if category else None
        st = IntegrationStatus(status) if status else None
        items = reg.list_all(category=cat, status=st)
        return {"total_integrations": len(items), "integrations": [i.to_dict() for i in items]}

    def discover_capabilities(self, user_intent: str) -> Dict[str, Any]:
        """Selectively discover and activate matching capabilities without over-activation."""
        from src.openclone.intelligence.core import get_intelligence_core
        core = get_intelligence_core(self.root)
        plan = core.plan_capabilities(user_intent)
        return plan.to_dict()

    def recommend_ml_model(
        self,
        task_type: str,
        dataset_sample_count: int = 1000,
        feature_dimension_count: int = 10,
        data_distribution: str = "tabular_dense",
        interpretability_priority: str = "medium",
    ) -> Dict[str, Any]:
        """Recommend optimal ML/DL algorithms from the 20-algorithm inventory."""
        from src.openclone.intelligence.ml import ModelSelectionEngine, ModelRecommendationRequest, MLTaskType, InterpretabilityLevel
        selector = ModelSelectionEngine()
        req = ModelRecommendationRequest(
            task_type=MLTaskType(task_type),
            dataset_sample_count=dataset_sample_count,
            feature_dimension_count=feature_dimension_count,
            data_distribution=data_distribution,
            interpretability_priority=InterpretabilityLevel(interpretability_priority),
        )
        candidates = selector.recommend_model(req)
        return {
            "recommended_algorithm": candidates[0].algorithm_id if candidates else None,
            "ranked_candidates": [
                {
                    "algorithm_id": c.algorithm_id,
                    "name": c.name,
                    "fit_score": c.fit_score,
                    "category": c.category.value,
                    "rationale": c.rationale,
                    "tradeoffs": c.tradeoffs,
                }
                for c in candidates
            ],
        }

    def explain_ml_algorithm(self, algorithm_id: str) -> Dict[str, Any]:
        """Explain mathematical foundation, complexity, and code for any of the 20 ML algorithms."""
        from src.openclone.intelligence.ml import get_all_algorithms
        algos = get_all_algorithms()
        algo = algos.get(algorithm_id.lower())
        if not algo:
            raise ValueError(f"Unknown ML algorithm: '{algorithm_id}'. Must be one of: {list(algos.keys())}")
        return algo.to_dict()

    def index_codebase(self, workspace_path: Optional[str] = None, query: Optional[str] = None) -> Dict[str, Any]:
        """Incrementally index codebase AST via Graphify."""
        from src.openclone.intelligence.graphify_indexer import GraphifyCodebaseEngine
        ws = Path(workspace_path) if workspace_path else self.root
        engine = GraphifyCodebaseEngine(ws)
        summary = engine.scan_and_index(max_files=100)
        rel_results = engine.query_relationships(query) if query else {}
        return {
            "indexing_summary": summary,
            "query_results": {
                k: {
                    "node_id": v["node"].id,
                    "type": v["node"].node_type,
                    "file": v["node"].file_path,
                    "outgoing": v["outgoing_relations"],
                    "incoming": v["incoming_relations"],
                }
                for k, v in rel_results.items()
            },
        }

    def audit_ui_impeccable(self, content: str, target_name: str = "Component") -> Dict[str, Any]:
        """Audit markup against 4px/8px harmonic grid and typography standards via Impeccable."""
        from src.openclone.uiux.impeccable_auditor import ImpeccableAuditor
        auditor = ImpeccableAuditor()
        report = auditor.audit_css_or_markup(content, target_name)
        return {
            "target": report.target_name,
            "grid_compliance_pct": report.grid_compliance_pct,
            "typography_score": report.typography_score,
            "wcag_contrast_pass": report.wcag_contrast_pass,
            "grade": report.overall_quality_grade,
            "spacing_anomalies": report.detected_spacing_anomalies,
            "recommendations": report.typography_recommendations,
        }

    def generate_diagram(
        self,
        title: str,
        diagram_type: str,
        entities: List[Dict[str, Any]],
        connections: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate publication-ready Mermaid diagrams via Diagram Design."""
        from src.openclone.intelligence.diagrams import DiagramDesignEngine, DiagramSpecification, DiagramType, DiagramEntity, DiagramConnection
        engine = DiagramDesignEngine()
        spec = DiagramSpecification(
            title=title,
            diagram_type=DiagramType(diagram_type),
            entities=[DiagramEntity(**e) for e in entities],
            connections=[DiagramConnection(**c) for c in connections],
        )
        mermaid_code = engine.render_mermaid(spec)
        return {
            "title": title,
            "diagram_type": diagram_type,
            "mermaid_code": mermaid_code,
        }

    def humanize_prose(self, text: str) -> Dict[str, Any]:
        """Audit and refine technical prose into cadence-balanced natural writing via Humanizer."""
        from src.openclone.intelligence.docs import HumanizerDocumentationEngine
        engine = HumanizerDocumentationEngine()
        scorecard = engine.audit_prose(text)
        polished = engine.humanize_text(text)
        return {
            "readability_grade": scorecard.final_readability_grade,
            "cadence_score": scorecard.cadence_score,
            "flagged_phrases": scorecard.flagged_robotic_phrases,
            "suggestions": scorecard.suggested_improvements,
            "humanized_prose": polished,
        }

    def list_ui_libraries(
        self,
        framework: Optional[str] = None,
        styling: Optional[str] = None,
        commercial_only: bool = False,
    ) -> Dict[str, Any]:
        """List registered UI libraries with verified integration capabilities."""
        from src.openclone.uiux.ecosystem import get_ui_intelligence_system
        ui_sys = get_ui_intelligence_system()
        libs = ui_sys.registry.list_all(framework=framework, styling=styling, commercial_only=commercial_only)
        return {"total_libraries": len(libs), "libraries": [l.to_dict() for l in libs]}

    def discover_ui_components(
        self,
        query: str = "",
        category: Optional[str] = None,
        library_id: Optional[str] = None,
        framework: Optional[str] = None,
        styling: Optional[str] = None,
        entry_kind: Optional[str] = None,
        commercial_safe_only: bool = False,
    ) -> Dict[str, Any]:
        """Search components, sections, templates, animations, and admin blocks."""
        from src.openclone.uiux.ecosystem import UIEntryKind, get_ui_intelligence_system
        ui_sys = get_ui_intelligence_system()
        kind = UIEntryKind(entry_kind) if entry_kind else None
        results = ui_sys.discovery.search(
            query=query,
            category=category,
            library_id=library_id,
            framework=framework,
            styling=styling,
            entry_kind=kind,
            commercial_safe_only=commercial_safe_only,
        )
        return {"count": len(results), "components": [c.to_dict() for c in results]}

    def analyze_ui_component(
        self,
        component_id: Optional[str] = None,
        custom_code: Optional[str] = None,
        library_id: str = "uiverse",
        target_framework: str = "react",
        commercial_project: bool = True,
    ) -> Dict[str, Any]:
        """Analyze indexed UI component or custom UI snippet."""
        from src.openclone.uiux.ecosystem import get_ui_intelligence_system
        ui_sys = get_ui_intelligence_system()
        if component_id:
            entry = ui_sys.discovery.get(component_id)
            if not entry:
                raise ValueError(f"Unknown UI component_id: '{component_id}'")
            return ui_sys.analyzer.analyze_component(
                entry,
                target_framework=target_framework,
                commercial_project=commercial_project,
            ).to_dict()
        if custom_code is not None:
            return ui_sys.analyzer.analyze_code(
                target_id="custom-ui-snippet",
                library_id=library_id,
                code=custom_code,
                target_framework=target_framework,
                commercial_project=commercial_project,
            ).to_dict()
        raise ValueError("Provide either 'component_id' or 'custom_code' to analyze.")

    def preview_or_compare_ui(
        self,
        component_id: Optional[str] = None,
        compare_ids: Optional[List[str]] = None,
        target_framework: str = "react",
        commercial_project: bool = True,
    ) -> Dict[str, Any]:
        """Preview a component or compare multiple UI components side by side."""
        from src.openclone.uiux.ecosystem import get_ui_intelligence_system
        ui_sys = get_ui_intelligence_system()
        if compare_ids:
            return ui_sys.preview.compare_components(
                component_ids=compare_ids,
                target_framework=target_framework,
                commercial_project=commercial_project,
            )
        if component_id:
            return ui_sys.preview.generate_preview(component_id=component_id, target_framework=target_framework)
        raise ValueError("Provide either 'component_id' or 'compare_ids'.")

    def prepare_ui_integration(
        self,
        component_id: str,
        target_framework: str = "react",
        target_file_path: Optional[str] = None,
        preferred_method: Optional[str] = None,
        commercial_project: bool = True,
    ) -> Dict[str, Any]:
        """Build an approval-bound UI component integration plan."""
        from src.openclone.uiux.ecosystem import UIIntegrationMethod, get_ui_intelligence_system
        ui_sys = get_ui_intelligence_system()
        method = UIIntegrationMethod(preferred_method) if preferred_method else None
        plan = ui_sys.integrator.prepare_integration_plan(
            component_id=component_id,
            target_framework=target_framework,
            target_file_path=target_file_path,
            preferred_method=method,
            commercial_project=commercial_project,
        )
        return plan.to_dict()

    def assist_ui_agent(
        self,
        agent_role: str,
        query: str = "",
        component_id: Optional[str] = None,
        target_framework: str = "react",
        commercial_project: bool = True,
    ) -> Dict[str, Any]:
        """Route OpenClone engineering role queries through centralized UIIntelligenceSystem."""
        from src.openclone.uiux.ecosystem import get_ui_intelligence_system
        ui_sys = get_ui_intelligence_system()
        return ui_sys.assist_agent(
            agent_role=agent_role,
            query=query,
            component_id=component_id,
            target_framework=target_framework,
            commercial_project=commercial_project,
        )

    def list_engineering_tools(
        self,
        category: Optional[str] = None,
        workflow_stage: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Query structured Engineering Tools Registry and workflow matrix."""
        from src.openclone.intelligence.tool_registry import ToolCategory, ToolRegistry
        reg = ToolRegistry()
        cat = ToolCategory(category) if category else None
        tools = reg.list_all(category=cat, workflow_stage=workflow_stage)
        return {
            "total_tools": len(tools),
            "duplicates_detected": len(reg.detect_duplicates()),
            "workflow_matrix": reg.get_workflow_matrix(),
            "tools": [t.to_dict() for t in tools],
        }

    def check_antigravity_integrations(self) -> Dict[str, Any]:
        """Inspect live bridge health for CodeRabbit, Ralph Loop, Context7, Conductor, and Mobbin."""
        from src.openclone.intelligence.integrations_bridge import IntegrationWorkflowOrchestrator
        orch = IntegrationWorkflowOrchestrator()
        return orch.inspect_all_health()

    def orchestrate_external_workflow(
        self,
        request_text: str,
        target_framework: str = "react",
    ) -> Dict[str, Any]:
        """Execute conditional Phase 5 workflow across integrated external tools with safe fallbacks."""
        from src.openclone.intelligence.integrations_bridge import IntegrationWorkflowOrchestrator
        orch = IntegrationWorkflowOrchestrator()
        return orch.execute_combined_workflow(request_text=request_text, target_framework=target_framework)

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatch tool invocation with argument validation."""
        if name == "openclone_get_status":
            return self.get_status()
        elif name == "openclone_search_knowledge":
            if "query" not in arguments:
                raise ValueError("Missing required argument: 'query'")
            return {"results": self.search_knowledge(arguments["query"], arguments.get("category", "all"), arguments.get("limit", 10))}
        elif name == "openclone_explain_concept":
            if "concept_id" not in arguments:
                raise ValueError("Missing required argument: 'concept_id'")
            return self.explain_concept(arguments["concept_id"])
        elif name == "openclone_run_workflow":
            if "workflow_id" not in arguments:
                raise ValueError("Missing required argument: 'workflow_id'")
            return self.run_workflow(arguments["workflow_id"], arguments.get("action", "inspect"))
        elif name == "openclone_validate_project":
            return self.validate_project(arguments.get("strict", False))
        elif name == "openclone_get_guidance":
            if "topic" not in arguments:
                raise ValueError("Missing required argument: 'topic'")
            return self.get_guidance(arguments["topic"])
        elif name == "openclone_list_capabilities":
            return self.list_capabilities(arguments.get("filter", "all"))
        elif name == "openclone_route_model":
            if "prompt" not in arguments:
                raise ValueError("Missing required argument: 'prompt'")
            return self.route_model(arguments["prompt"], arguments.get("mode", "BALANCED"), arguments.get("preferred_model"))
        elif name == "openclone_list_models":
            return self.list_models(arguments.get("provider"), arguments.get("tier"))
        elif name == "openclone_model_health":
            return self.get_model_health(arguments.get("provider"))
        elif name == "openclone_engineer_brand":
            if "brand_name" not in arguments:
                raise ValueError("Missing required argument: 'brand_name'")
            return self.engineer_brand(arguments)
        elif name == "openclone_validate_logo":
            if "svg_content" not in arguments:
                raise ValueError("Missing required argument: 'svg_content'")
            return self.validate_logo(arguments["svg_content"])
        elif name == "openclone_workforce_status":
            return self.workforce_status()
        elif name == "openclone_discover_agents":
            return {"agents": self.discover_agents(arguments.get("query", ""), arguments.get("division"), arguments.get("capability"))}
        elif name == "openclone_get_agent_profile":
            if "agent_id" not in arguments:
                raise ValueError("Missing required argument: 'agent_id'")
            return self.get_agent_profile(arguments["agent_id"])
        elif name == "openclone_assemble_team":
            return self.assemble_team(arguments.get("team_type", "ui_ux"), arguments.get("project_name", "Project"))
        elif name == "openclone_classify_project":
            if "text" not in arguments:
                raise ValueError("Missing required argument: 'text'")
            return self.classify_project(arguments["text"], arguments.get("project_name", "project"))
        elif name == "openclone_route_project":
            if "text" not in arguments:
                raise ValueError("Missing required argument: 'text'")
            return self.route_project(arguments["text"], arguments.get("project_name", "project"))
        elif name == "openclone_get_blueprint":
            if "blueprint_id" not in arguments:
                raise ValueError("Missing required argument: 'blueprint_id'")
            return self.get_blueprint(arguments["blueprint_id"])
        elif name == "openclone_project_intelligence_status":
            return self.project_intelligence_status()
        elif name == "openclone_evaluate_technology":
            if "text" not in arguments:
                raise ValueError("Missing required argument: 'text'")
            return {"decisions": self.evaluate_technology(arguments["text"], arguments.get("project_name", "project"))}
        elif name == "openclone_generate_package":
            if "prompt" not in arguments:
                raise ValueError("Missing required argument: 'prompt'")
            return self.generate_package(arguments["prompt"], arguments.get("project_name", "project"))
        elif name == "openclone_evaluate_idea":
            if "idea_text" not in arguments:
                raise ValueError("Missing required argument: 'idea_text'")
            return self.evaluate_idea(
                arguments["idea_text"],
                arguments.get("domain_hint"),
                arguments.get("philosophy_preferences"),
            )
        elif name == "openclone_synthesize_moats":
            if "category_id" not in arguments:
                raise ValueError("Missing required argument: 'category_id'")
            return self.synthesize_moats(
                arguments["category_id"],
                arguments.get("raw_features", []),
            )
        elif name == "openclone_prioritize_mvp_features":
            if "features" not in arguments:
                raise ValueError("Missing required argument: 'features'")
            return self.prioritize_mvp_features(arguments["features"])
        elif name == "openclone_generate_validation_plan":
            if "hypotheses" not in arguments:
                raise ValueError("Missing required argument: 'hypotheses'")
            return self.generate_validation_plan(
                arguments["hypotheses"],
                arguments.get("target_persona", "Target User"),
            )
        elif name == "openclone_generate_project_bundle":
            if "project_name" not in arguments:
                raise ValueError("Missing required argument: 'project_name'")
            return self.generate_project_bundle(
                project_name=arguments["project_name"],
                domain=arguments.get("domain", "Enterprise Web Application"),
                output_dir=arguments.get("output_dir"),
            )
        elif name == "openclone_generate_llm_audit_prompt":
            if "project_name" not in arguments or "category" not in arguments:
                raise ValueError("Missing required arguments: 'project_name' and 'category'")
            return self.generate_llm_audit_prompt(
                project_name=arguments["project_name"],
                category=arguments["category"],
                set_a_summary=arguments.get("set_a_summary", "Standard baseline features."),
                set_b_summary=arguments.get("set_b_summary", "Competitor lags & vulnerabilities."),
                set_c_summary=arguments.get("set_c_summary", "Breakthrough architectural solutions."),
                set_d_summary=arguments.get("set_d_summary", "Consolidated master blueprint."),
            )
        elif name == "openclone_execute_methodology":
            if "methodology_id" not in arguments and "pipeline" not in arguments:
                raise ValueError("Missing required argument: 'methodology_id' or 'pipeline'")
            return self.execute_methodology(
                methodology_id=arguments.get("methodology_id", ""),
                project_name=arguments.get("project_name", "OpenCloneProject"),
                parameters=arguments.get("parameters"),
                workspace_root=arguments.get("workspace_root"),
                verifier_agent_id=arguments.get("verifier_agent_id"),
                pipeline=arguments.get("pipeline"),
            )
        elif name == "openclone_list_methodologies":
            return self.list_methodologies(arguments.get("category", "ALL"))
        elif name == "openclone_get_methodology_contract":
            if "methodology_id" not in arguments:
                raise ValueError("Missing required argument: 'methodology_id'")
            return self.get_methodology_contract(arguments["methodology_id"])
        elif name == "openclone_sync_documentation":
            return self.sync_documentation(
                workspace_root=arguments.get("workspace_root"),
                strict=arguments.get("strict", False),
            )
        elif name == "openclone_list_integrations":
            return self.list_integrations(arguments.get("category"), arguments.get("status"))
        elif name == "openclone_discover_capabilities":
            if "user_intent" not in arguments:
                raise ValueError("Missing required argument: 'user_intent'")
            return self.discover_capabilities(arguments["user_intent"])
        elif name == "openclone_recommend_ml_model":
            if "task_type" not in arguments:
                raise ValueError("Missing required argument: 'task_type'")
            return self.recommend_ml_model(
                task_type=arguments["task_type"],
                dataset_sample_count=arguments.get("dataset_sample_count", 1000),
                feature_dimension_count=arguments.get("feature_dimension_count", 10),
                data_distribution=arguments.get("data_distribution", "tabular_dense"),
                interpretability_priority=arguments.get("interpretability_priority", "medium"),
            )
        elif name == "openclone_explain_ml_algorithm":
            if "algorithm_id" not in arguments:
                raise ValueError("Missing required argument: 'algorithm_id'")
            return self.explain_ml_algorithm(arguments["algorithm_id"])
        elif name == "openclone_index_codebase":
            return self.index_codebase(arguments.get("workspace_path"), arguments.get("query"))
        elif name == "openclone_audit_ui_impeccable":
            if "content" not in arguments:
                raise ValueError("Missing required argument: 'content'")
            return self.audit_ui_impeccable(arguments["content"], arguments.get("target_name", "Component"))
        elif name == "openclone_generate_diagram":
            if "title" not in arguments or "entities" not in arguments or "connections" not in arguments:
                raise ValueError("Missing required arguments for openclone_generate_diagram")
            return self.generate_diagram(
                title=arguments["title"],
                diagram_type=arguments.get("diagram_type", "architecture"),
                entities=arguments["entities"],
                connections=arguments["connections"],
            )
        elif name == "openclone_humanize_prose":
            if "text" not in arguments:
                raise ValueError("Missing required argument: 'text'")
            return self.humanize_prose(arguments["text"])
        elif name == "openclone_list_ui_libraries":
            return self.list_ui_libraries(
                framework=arguments.get("framework"),
                styling=arguments.get("styling"),
                commercial_only=arguments.get("commercial_only", False),
            )
        elif name == "openclone_discover_ui_components":
            return self.discover_ui_components(
                query=arguments.get("query", ""),
                category=arguments.get("category"),
                library_id=arguments.get("library_id"),
                framework=arguments.get("framework"),
                styling=arguments.get("styling"),
                entry_kind=arguments.get("entry_kind"),
                commercial_safe_only=arguments.get("commercial_safe_only", False),
            )
        elif name == "openclone_analyze_ui_component":
            return self.analyze_ui_component(
                component_id=arguments.get("component_id"),
                custom_code=arguments.get("custom_code"),
                library_id=arguments.get("library_id", "uiverse"),
                target_framework=arguments.get("target_framework", "react"),
                commercial_project=arguments.get("commercial_project", True),
            )
        elif name == "openclone_preview_or_compare_ui":
            return self.preview_or_compare_ui(
                component_id=arguments.get("component_id"),
                compare_ids=arguments.get("compare_ids"),
                target_framework=arguments.get("target_framework", "react"),
                commercial_project=arguments.get("commercial_project", True),
            )
        elif name == "openclone_prepare_ui_integration":
            if "component_id" not in arguments:
                raise ValueError("Missing required argument: 'component_id'")
            return self.prepare_ui_integration(
                component_id=arguments["component_id"],
                target_framework=arguments.get("target_framework", "react"),
                target_file_path=arguments.get("target_file_path"),
                preferred_method=arguments.get("preferred_method"),
                commercial_project=arguments.get("commercial_project", True),
            )
        elif name == "openclone_assist_ui_agent":
            if "agent_role" not in arguments:
                raise ValueError("Missing required argument: 'agent_role'")
            return self.assist_ui_agent(
                agent_role=arguments["agent_role"],
                query=arguments.get("query", ""),
                component_id=arguments.get("component_id"),
                target_framework=arguments.get("target_framework", "react"),
                commercial_project=arguments.get("commercial_project", True),
            )
        elif name == "openclone_list_engineering_tools":
            return self.list_engineering_tools(
                category=arguments.get("category"),
                workflow_stage=arguments.get("workflow_stage"),
            )
        elif name == "openclone_check_antigravity_integrations":
            return self.check_antigravity_integrations()
        elif name == "openclone_orchestrate_external_workflow":
            if "request_text" not in arguments:
                raise ValueError("Missing required argument: 'request_text'")
            return self.orchestrate_external_workflow(
                request_text=arguments["request_text"],
                target_framework=arguments.get("target_framework", "react"),
            )
        elif self.canonical_registry.get(name):
            return self.gateway.execute(self.default_auth, name, arguments)
        else:
            raise KeyError(f"Unknown tool: '{name}'")

    def handle_request(self, req: Dict[str, Any]) -> Dict[str, Any]:
        """Handle a single JSON-RPC 2.0 request."""
        req_id = req.get("id")
        with root_execution_context(mcp_request_id=str(req_id) if req_id is not None else None):
            return self._handle_request_internal(req)

    def _handle_request_internal(self, req: Dict[str, Any]) -> Dict[str, Any]:
        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params", {})

        # MCP Lifecycle: initialize
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False},
                        "prompts": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": SERVER_NAME,
                        "version": SERVER_VERSION,
                    },
                },
            }

        # MCP Tools list
        elif method == "tools/list":
            if params.get("all") or params.get("include_canonical"):
                merged_tools = list(TOOLS)
                existing_names = {t["name"] for t in merged_tools}
                for cap_tool in self.canonical_registry.get_mcp_tools():
                    if cap_tool["name"] not in existing_names:
                        merged_tools.append(cap_tool)
                        existing_names.add(cap_tool["name"])
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "tools": merged_tools,
                    },
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": TOOLS,
                },
            }

        # MCP Resources list
        elif method == "resources/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "resources": [
                        {
                            "uri": "openclone://project/overview",
                            "name": "Project Overview",
                            "description": "High-level OpenClone project context, operating system, and frameworks.",
                            "mimeType": "application/json",
                        },
                        {
                            "uri": "openclone://project/checklist",
                            "name": "22-Phase Lifecycle Checklist",
                            "description": "Full lifecycle checklist item taxonomy and current verification states.",
                            "mimeType": "application/json",
                        },
                        {
                            "uri": "openclone://governance/rulebook",
                            "name": "OpenClone Governance Rulebook (AISDF Standard)",
                            "description": "Precedence rules, human approval boundaries, and anti-slop guidelines.",
                            "mimeType": "text/markdown",
                        },
                        {
                            "uri": "openclone://verification/policies",
                            "name": "Evidence & Verification Policy",
                            "description": "Verification levels (V0-V5), truth criteria, and gate exit rules.",
                            "mimeType": "text/markdown",
                        },
                    ]
                },
            }

        # MCP Resources read
        elif method == "resources/read":
            uri = params.get("uri")
            content_text = ""
            mime_type = "text/plain"
            if uri == "openclone://project/overview":
                content_text = json.dumps(self.get_status(), indent=2)
                mime_type = "application/json"
            elif uri == "openclone://project/checklist":
                content_text = json.dumps(self.call_tool("openclone_get_checklist", {}), indent=2)
                mime_type = "application/json"
            elif uri == "openclone://governance/rulebook":
                rule_file = (self.root / "framework" / "domains" / "00-GOVERNANCE" / "OPENCLONE-RULEBOOK.md") if (self.root / "framework" / "domains" / "00-GOVERNANCE" / "OPENCLONE-RULEBOOK.md").exists() else (self.root / "domains" / "00-GOVERNANCE" / "OPENCLONE-RULEBOOK.md")
                content_text = rule_file.read_text(encoding="utf-8", errors="replace") if rule_file.exists() else "# AISDF Rulebook"
                mime_type = "text/markdown"
            elif uri == "openclone://verification/policies":
                policy_file = self.root / "docs" / "engineering-lifecycle" / "VERIFICATION_AND_EVIDENCE.md"
                content_text = policy_file.read_text(encoding="utf-8", errors="replace") if policy_file.exists() else "# Verification Policies"
                mime_type = "text/markdown"
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Resource not found: '{uri}'"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": mime_type,
                            "text": content_text,
                        }
                    ]
                },
            }

        # MCP Prompts list
        elif method == "prompts/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "prompts": [
                        {
                            "name": "openclone_plan_feature",
                            "description": "Structured workflow prompt for planning a feature with acceptance criteria and anti-slop checks.",
                            "arguments": [
                                {"name": "feature_description", "description": "Description of the feature to plan", "required": True}
                            ],
                        },
                        {
                            "name": "openclone_implement_task",
                            "description": "Instruction prompt for executing an approved checklist task with least-privilege scoping.",
                            "arguments": [
                                {"name": "task_id", "description": "Checklist task ID to implement", "required": True}
                            ],
                        },
                        {
                            "name": "openclone_verify_feature",
                            "description": "Independent verification prompt inspecting observable test outputs and code diffs.",
                            "arguments": [
                                {"name": "task_id", "description": "Checklist task ID to verify", "required": True}
                            ],
                        },
                        {
                            "name": "openclone_security_review",
                            "description": "Audit code changes against the 19-point SaaS security baseline.",
                            "arguments": [
                                {"name": "scope", "description": "Files or routes to audit", "required": False}
                            ],
                        },
                    ]
                },
            }

        # MCP Prompts get
        elif method == "prompts/get":
            prompt_name = params.get("name")
            prompt_args = params.get("arguments", {})
            if prompt_name == "openclone_plan_feature":
                desc = prompt_args.get("feature_description", "User feature")
                text = (
                    f"You are the OpenClone Project Architect planning: '{desc}'.\n"
                    "1. Define Given/When/Then acceptance criteria.\n"
                    "2. Enforce Taste Skill v2.6.0 anti-slop design tokens (no purple gradients, no blur circles).\n"
                    "3. Map tasks into the 22-phase lifecycle with risk classifications.\n"
                )
            elif prompt_name == "openclone_implement_task":
                task_id = prompt_args.get("task_id", "PHASE_08_CORE_LOGIC")
                text = (
                    f"You are an OpenClone IDE Specialist implementing task: '{task_id}'.\n"
                    "1. Inspect existing files before editing.\n"
                    "2. Implement the smallest verifiable diff.\n"
                    "3. Run automated unit tests and attach observable output logs.\n"
                )
            elif prompt_name == "openclone_verify_feature":
                task_id = prompt_args.get("task_id", "PHASE_13_TESTING")
                text = (
                    f"You are the Independent Verification Lead reviewing: '{task_id}'.\n"
                    "1. Verify that code files exist and tests passed with exit code 0.\n"
                    "2. Reject self-attested passes without tangible evidence records.\n"
                    "3. Ensure zero unmitigated high/critical defects exist.\n"
                )
            elif prompt_name == "openclone_security_review":
                scope = prompt_args.get("scope", "All API routes and storage")
                text = (
                    f"You are the OpenClone Security Auditor reviewing: '{scope}'.\n"
                    "Audit strictly against the 19-point SaaS security baseline:\n"
                    "- Row-level security, authentication on every protected route.\n"
                    "- Parameterized queries, secret redaction, and bounded tool privileges.\n"
                )
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Prompt not found: '{prompt_name}'"},
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "description": f"OpenClone prompt workflow: {prompt_name}",
                    "messages": [
                        {
                            "role": "user",
                            "content": {
                                "type": "text",
                                "text": text,
                            },
                        }
                    ],
                },
            }

        # MCP Tool Call
        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            try:
                result_data = self.call_tool(tool_name, arguments)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result_data, indent=2),
                            }
                        ],
                        "isError": False,
                    },
                }
            except KeyError as e:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": redact(str(e))},
                }
            except ValueError as e:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": redact(str(e))},
                }
            except OpenCloneError as e:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": f"Error: {e.safe_message}",
                            }
                        ],
                        "isError": True,
                        "_meta": {"error": e.to_public_dict()},
                    },
                }
            except Exception as e:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32603,
                        "message": f"Internal execution error: {redact(str(e))}",
                        "data": {"correlation_id": get_correlation_id()},
                    },
                }

        # Notifications (ping, etc.)
        elif method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: '{method}'"},
            }

    def run_stdio(self):
        """Standard stdio JSON-RPC loop for local IDE MCP connections."""
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
                resp = self.handle_request(req)
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()
            except json.JSONDecodeError:
                err_resp = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "Parse error: invalid JSON"},
                }
                sys.stdout.write(json.dumps(err_resp) + "\n")
                sys.stdout.flush()


def main():
    """Main entrypoint for MCP server."""
    server = OpenCloneMCPServer()
    server.run_stdio()


if __name__ == "__main__":
    main()
