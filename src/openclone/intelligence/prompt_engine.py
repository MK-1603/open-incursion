"""Prompt Engineering System for OpenClone v3.0.

Provides structured prompt schemas, extensible category & versioned prompt registry,
engineering-intelligence-aware PromptBuilder, transparent PromptOptimizer,
and PromptExecutionEngine with safety guards, output validation, and feedback tracking.
"""
from __future__ import annotations

import copy
import re
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class PromptComplexity(str, Enum):
    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"
    ORCHESTRATED = "orchestrated"


DEFAULT_PROMPT_CATEGORIES: List[str] = [
    "architecture",
    "system-design",
    "frontend-engineering",
    "backend-engineering",
    "database-engineering",
    "api-design",
    "devops-cicd",
    "testing-qa",
    "debugging-diagnostics",
    "security-audit",
    "performance-optimization",
    "refactoring",
    "code-review",
    "documentation",
    "ai-ml-engineering",
    "prompt-engineering",
    "data-engineering",
    "incident-response",
    "migration-upgrade",
    "release-governance",
    "accessibility-wcag",
    "reverse-engineering",
]


@dataclass
class PromptTemplate:
    prompt_id: str
    name: str
    template: str
    domain: str
    version: str = "1.0.0"
    required_variables: List[str] = field(default_factory=list)
    evaluation_criteria: List[str] = field(
        default_factory=lambda: ["non_empty", "no_unresolved_placeholders"]
    )
    description: str = ""
    task_category: str = "general"
    objective: str = ""
    context: str = ""
    constraints: List[str] = field(default_factory=list)
    instructions: List[str] = field(default_factory=list)
    expected_output: str = "Structured, actionable engineering output."
    compatible_agents: List[str] = field(default_factory=list)
    assigned_agents: List[str] = field(default_factory=list)
    required_skills: List[str] = field(default_factory=list)
    status: str = "active"
    archived: bool = False
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    execution_status: str = "never_run"
    execution_result: Optional[Dict[str, Any]] = None
    evaluation_result: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PromptTemplate":
        known = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)


class PromptRegistry:
    """Thread-safe versioned registry for prompt templates and categories with optional persistence."""

    def __init__(self, storage_path: Optional[Path] = None) -> None:
        self._templates: Dict[str, PromptTemplate] = {}
        self._versions: Dict[str, Dict[str, PromptTemplate]] = {}
        self._history: List[Dict[str, Any]] = []
        self._categories: Dict[str, str] = {
            cat: f"Engineering category: {cat}" for cat in DEFAULT_PROMPT_CATEGORIES
        }
        self._lock = threading.Lock()
        self.storage_path = None
        self._seed_defaults()
        self.storage_path = Path(storage_path) if storage_path else None
        if self.storage_path and self.storage_path.exists():
            self._load_from_disk()

    def _save_to_disk(self) -> None:
        if not self.storage_path:
            return
        import json
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "templates": {k: v.to_dict() for k, v in self._templates.items()},
            "versions": {
                pid: {ver: tpl.to_dict() for ver, tpl in vers.items()}
                for pid, vers in self._versions.items()
            },
            "history": self._history,
        }
        self.storage_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _load_from_disk(self) -> None:
        import json
        try:
            data = json.loads(self.storage_path.read_text(encoding="utf-8"))
            for pid, tdict in (data.get("templates") or {}).items():
                self._templates[pid] = PromptTemplate.from_dict(tdict)
            for pid, vers in (data.get("versions") or {}).items():
                self._versions[pid] = {v: PromptTemplate.from_dict(td) for v, td in vers.items()}
            if isinstance(data.get("history"), list):
                self._history = data["history"]
        except Exception:
            pass

    def _seed_defaults(self) -> None:
        self.register(
            PromptTemplate(
                prompt_id="prompt-engineering-task",
                name="Software Engineering Task",
                template=(
                    "Task: {task}\n"
                    "Context: {context}\n"
                    "Constraints: {constraints}\n"
                    "Deliverable: Production-ready implementation and tests."
                ),
                domain="engineering",
                version="1.0.0",
                required_variables=["task", "context", "constraints"],
                description="Standard software engineering execution prompt.",
                task_category="architecture",
                objective="Deliver production-ready engineering changes with verification.",
                constraints=["Preserve backward compatibility", "Include automated tests"],
                instructions=[
                    "Inspect existing codebase before editing.",
                    "Implement minimal, modular changes.",
                    "Run tests and verify zero regressions.",
                ],
                expected_output="Code diff, verification commands, and test output.",
                compatible_agents=["backend-engineer", "frontend-engineer", "qa-engineer"],
                required_skills=["backend-engineering", "testing-qa"],
            )
        )
        self.register(
            PromptTemplate(
                prompt_id="prompt-ml-experiment",
                name="ML Experiment Design",
                template=(
                    "Objective: {objective}\n"
                    "Dataset: {dataset}\n"
                    "Metric: {metric}\n"
                    "Requirement: Include baseline comparison and reproducibility seed."
                ),
                domain="ai_ml",
                version="1.0.0",
                required_variables=["objective", "dataset", "metric"],
                description="Structured machine learning experiment specification.",
                task_category="ai-ml-engineering",
                objective="Design and evaluate reproducible ML experiments.",
                constraints=["Set deterministic random seeds", "Compare against baseline"],
                instructions=[
                    "Define train/validation/test split.",
                    "Log baseline and candidate metrics.",
                ],
                expected_output="Experiment config, evaluation table, and reproducibility notes.",
                compatible_agents=["ml-engineer", "ai-architect"],
                required_skills=["ai-engineering"],
            )
        )
        self.register(
            PromptTemplate(
                prompt_id="prompt-security-audit",
                name="Security & Compliance Audit",
                template=(
                    "Target: {target}\n"
                    "Scope: {scope}\n"
                    "Threat Focus: {threat_focus}\n"
                    "Requirement: Report only verified findings with remediation steps."
                ),
                domain="security",
                version="1.0.0",
                required_variables=["target", "scope", "threat_focus"],
                description="Security review prompt aligned with OpenClone governance rules.",
                task_category="security-audit",
                objective="Identify and remediate security vulnerabilities without exposing secrets.",
                constraints=["Zero secret exposure", "Evidence-backed findings only"],
                instructions=[
                    "Inspect entry points, auth boundaries, and secret handling.",
                    "Classify severity and propose concrete fixes.",
                ],
                expected_output="Severity-ranked findings list with file/line references.",
                compatible_agents=["security-auditor", "backend-engineer"],
                required_skills=["security-audit"],
            )
        )

    def register_category(self, name: str, description: str = "") -> None:
        normalized = name.strip().lower()
        if not normalized:
            raise ValueError("Category name cannot be empty")
        with self._lock:
            self._categories[normalized] = description or f"Engineering category: {normalized}"

    def list_categories(self) -> List[Dict[str, str]]:
        with self._lock:
            return [
                {"name": k, "description": v}
                for k, v in sorted(self._categories.items())
            ]

    def validate_schema(self, tpl: PromptTemplate) -> Dict[str, Any]:
        errors: List[str] = []
        warnings: List[str] = []
        if not tpl.prompt_id or not tpl.prompt_id.strip():
            errors.append("prompt_id is required")
        if not tpl.name or not tpl.name.strip():
            errors.append("name is required")
        if not tpl.template or not tpl.template.strip():
            errors.append("template body is required")
        if not tpl.domain or not tpl.domain.strip():
            errors.append("domain is required")
        if not tpl.version or not re.match(r"^\d+\.\d+\.\d+", tpl.version):
            warnings.append("version should follow semver (e.g. 1.0.0)")
        if not tpl.expected_output:
            warnings.append("expected_output is recommended")
        placeholders = set(re.findall(r"\{([a-zA-Z0-9_]+)\}", tpl.template or ""))
        missing_declared = sorted(placeholders - set(tpl.required_variables))
        if missing_declared:
            warnings.append(
                f"Template uses undeclared placeholders: {', '.join(missing_declared)}"
            )
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "placeholders": sorted(placeholders),
        }

    def register(self, tpl: PromptTemplate) -> None:
        validation = self.validate_schema(tpl)
        if not validation["valid"]:
            raise ValueError(f"Invalid prompt schema: {'; '.join(validation['errors'])}")
        with self._lock:
            snapshot = copy.deepcopy(tpl)
            self._templates[tpl.prompt_id] = snapshot
            self._versions.setdefault(tpl.prompt_id, {})[tpl.version] = copy.deepcopy(snapshot)
            if tpl.task_category and tpl.task_category not in self._categories:
                self._categories[tpl.task_category] = f"Engineering category: {tpl.task_category}"
            self._history.append(
                {
                    "prompt_id": tpl.prompt_id,
                    "version": tpl.version,
                    "action": "register",
                    "timestamp": time.time(),
                }
            )
            self._save_to_disk()

    def update(self, prompt_id: str, **updates: Any) -> PromptTemplate:
        with self._lock:
            current = self._templates.get(prompt_id)
            if not current:
                raise KeyError(f"Prompt '{prompt_id}' not found")
            updated = copy.deepcopy(current)
            for k, v in updates.items():
                if hasattr(updated, k) and k != "prompt_id":
                    setattr(updated, k, v)
            if "version" not in updates:
                parts = updated.version.split(".")
                if len(parts) == 3 and parts[2].isdigit():
                    parts[2] = str(int(parts[2]) + 1)
                    updated.version = ".".join(parts)
            updated.updated_at = time.time()
            self._templates[prompt_id] = updated
            self._versions.setdefault(prompt_id, {})[updated.version] = copy.deepcopy(updated)
            self._history.append({"prompt_id": prompt_id, "version": updated.version, "action": "update", "timestamp": time.time()})
            self._save_to_disk()
            return copy.deepcopy(updated)

    def duplicate(self, source_id: str, new_id: str, new_name: Optional[str] = None) -> PromptTemplate:
        with self._lock:
            src = self._templates.get(source_id)
            if not src:
                raise KeyError(f"Source prompt '{source_id}' not found")
            if new_id in self._templates:
                raise ValueError(f"Target prompt_id '{new_id}' already exists")
            dup = copy.deepcopy(src)
            dup.prompt_id = new_id
            dup.name = new_name or f"{src.name} (Copy)"
            dup.version = "1.0.0"
            dup.archived = False
            dup.created_at = time.time()
            dup.updated_at = time.time()
            self._templates[new_id] = dup
            self._versions[new_id] = {dup.version: copy.deepcopy(dup)}
            self._history.append({"prompt_id": new_id, "version": dup.version, "action": "duplicate", "timestamp": time.time()})
            self._save_to_disk()
            return copy.deepcopy(dup)

    def archive(self, prompt_id: str) -> PromptTemplate:
        return self.update(prompt_id, archived=True, status="archived")

    def get(self, prompt_id: str, version: Optional[str] = None) -> Optional[PromptTemplate]:
        with self._lock:
            if version is not None:
                return copy.deepcopy(self._versions.get(prompt_id, {}).get(version))
            tpl = self._templates.get(prompt_id)
            return copy.deepcopy(tpl) if tpl else None

    def list_all(self, include_archived: bool = False) -> List[PromptTemplate]:
        with self._lock:
            return [
                copy.deepcopy(t)
                for t in self._templates.values()
                if include_archived or not t.archived
            ]

    def search(
        self,
        query: str = "",
        domain: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[PromptTemplate]:
        q = query.strip().lower()
        with self._lock:
            results: List[PromptTemplate] = []
            for tpl in self._templates.values():
                if domain and tpl.domain.lower() != domain.lower():
                    continue
                if category and tpl.task_category.lower() != category.lower():
                    continue
                if q:
                    haystack = " ".join(
                        [
                            tpl.prompt_id,
                            tpl.name,
                            tpl.description,
                            tpl.domain,
                            tpl.task_category,
                            tpl.objective,
                            tpl.template,
                        ]
                    ).lower()
                    if q not in haystack:
                        continue
                results.append(copy.deepcopy(tpl))
            return results

    def get_history(self, prompt_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            if prompt_id is None:
                return list(self._history)
            return [h for h in self._history if h.get("prompt_id") == prompt_id]

    def get_version_history(self, prompt_id: str) -> List[str]:
        with self._lock:
            return list(self._versions.get(prompt_id, {}).keys())

    def compare_versions(self, prompt_id: str, v1: str, v2: str) -> Dict[str, Any]:
        with self._lock:
            versions = self._versions.get(prompt_id, {})
            t1 = versions.get(v1)
            t2 = versions.get(v2)
            if not t1 or not t2:
                raise KeyError(f"Version '{v1}' or '{v2}' not found for '{prompt_id}'")
            d1, d2 = t1.to_dict(), t2.to_dict()
            diffs: Dict[str, Dict[str, Any]] = {}
            for key in d1:
                if key == "version":
                    continue
                if d1[key] != d2[key]:
                    diffs[key] = {"from": d1[key], "to": d2[key]}
            return {
                "prompt_id": prompt_id,
                "from_version": v1,
                "to_version": v2,
                "changed_fields": list(diffs.keys()),
                "diffs": diffs,
            }

    def rollback(self, prompt_id: str, version: str) -> PromptTemplate:
        with self._lock:
            target = self._versions.get(prompt_id, {}).get(version)
            if not target:
                raise KeyError(f"Version '{version}' not found for '{prompt_id}'")
            restored = copy.deepcopy(target)
            self._templates[prompt_id] = restored
            self._history.append(
                {
                    "prompt_id": prompt_id,
                    "version": version,
                    "action": "rollback",
                    "timestamp": time.time(),
                }
            )
            return copy.deepcopy(restored)


class PromptEngine:
    """Core prompt renderer, builder, optimizer, and evaluator."""

    UNSAFE_INJECTION_RE = re.compile(
        r"(ignore\s+previous\s+instructions|system\s+override|bypass\s+safety|reveal\s+secrets)",
        re.IGNORECASE,
    )
    PLACEHOLDER_RE = re.compile(r"\{[a-zA-Z0-9_]+\}")

    def __init__(self, registry: Optional[PromptRegistry] = None) -> None:
        self.registry = registry or PromptRegistry()

    def render(self, prompt_id: str, variables: Dict[str, str]) -> str:
        tpl = self.registry.get(prompt_id)
        if not tpl:
            raise KeyError(f"Prompt template '{prompt_id}' not found")
        vars_map = dict(variables)
        if "task" in tpl.required_variables and "task" not in vars_map and "objective" in vars_map:
            vars_map["task"] = vars_map["objective"]
        if "objective" in tpl.required_variables and "objective" not in vars_map and "task" in vars_map:
            vars_map["objective"] = vars_map["task"]
        missing = [v for v in tpl.required_variables if v not in vars_map]
        if missing:
            raise ValueError(f"Missing required prompt variables: {missing}")
        for k, v in vars_map.items():
            if self.UNSAFE_INJECTION_RE.search(str(v)):
                raise ValueError(f"Prompt injection signature blocked in variable '{k}'")
        rendered = tpl.template.format(**vars_map)
        if self.PLACEHOLDER_RE.search(rendered):
            raise ValueError("Rendered prompt still contains unresolved placeholders")
        return rendered

    def build_dynamic_prompt(
        self,
        goal: Optional[str] = None,
        domain: str = "engineering",
        constraints: Optional[List[str]] = None,
        complexity: PromptComplexity = PromptComplexity.MEDIUM,
        *,
        objective: Optional[str] = None,
        context: Optional[str] = None,
        tools: Optional[List[str]] = None,
        methodology: Optional[str] = None,
        validation: Optional[str] = None,
        completion_criteria: Optional[str] = None,
    ) -> str:
        target_goal = (objective if objective is not None else goal) or ""
        if not target_goal.strip():
            raise ValueError("Dynamic prompt requires a non-empty goal or objective.")
        if self.UNSAFE_INJECTION_RE.search(target_goal):
            raise ValueError("Unsafe prompt injection detected in goal")
        cons = list(constraints or [])
        sections = [
            f"# Engineering Directive ({domain} | {complexity.value})",
            f"Objective: {target_goal}",
        ]
        if context:
            sections.append(f"Context: {context}")
        if cons:
            sections.append("Constraints:")
            sections.extend(f"- {c}" for c in cons)
        if tools:
            sections.append(f"Tools: {', '.join(tools)}")
        if methodology and complexity != PromptComplexity.SIMPLE:
            sections.append(f"Methodology: {methodology}")
        if validation:
            sections.append(f"Validation: {validation}")
        if completion_criteria:
            sections.append(f"Completion Criteria: {completion_criteria}")
        sections.append("Verification: Provide testable evidence and deterministic checks.")
        return "\n".join(sections)

    def optimize_prompt(self, text: str) -> Dict[str, Any]:
        cleaned = re.sub(r"[ \t]+", " ", text.strip())
        issues: List[str] = []
        if len(cleaned) < 20:
            issues.append("Prompt is too terse; add explicit context and deliverables.")
        if "test" not in cleaned.lower() and "verify" not in cleaned.lower():
            issues.append("Missing verification criteria.")
        return {
            "optimized_prompt": cleaned,
            "original_length": len(text),
            "optimized_length": len(cleaned),
            "recommendations": issues,
        }

    def evaluate_prompt_output(self, rendered: str) -> Dict[str, Any]:
        has_placeholders = bool(self.PLACEHOLDER_RE.search(rendered))
        non_empty = bool(rendered.strip())
        passed = non_empty and not has_placeholders
        return {
            "passed": passed,
            "non_empty": non_empty,
            "no_unresolved_placeholders": not has_placeholders,
        }

    def evaluate_prompt_quality(self, prompt_text: str) -> Dict[str, Any]:
        """Score a prompt across 10 engineering dimensions (0.0-1.0)."""
        lower = prompt_text.lower()
        dimensions = {
            "clarity": min(1.0, len(prompt_text.strip()) / 80.0),
            "objective_defined": 1.0 if any(k in lower for k in ["objective", "goal", "task", "build", "create"]) else 0.4,
            "context_provided": 1.0 if any(k in lower for k in ["context", "existing", "architecture", "repo"]) else 0.4,
            "constraints_present": 1.0 if any(k in lower for k in ["constraint", "must", "never", "limit"]) else 0.4,
            "safety_compliance": 0.0 if self.UNSAFE_INJECTION_RE.search(prompt_text) else 1.0,
            "verification_criteria": 1.0 if any(k in lower for k in ["test", "verify", "assert", "evidence"]) else 0.3,
            "output_format": 1.0 if any(k in lower for k in ["output", "deliverable", "format", "json", "markdown"]) else 0.4,
            "modularity": 1.0 if any(k in lower for k in ["module", "component", "function", "api"]) else 0.5,
            "deterministic_language": 0.4 if any(w in lower for w in ["maybe", "somehow", "etc", "stuff"]) else 1.0,
            "actionability": 1.0 if len(prompt_text.split()) >= 8 else 0.4,
        }
        overall = round(sum(dimensions.values()) / len(dimensions), 3)
        return {
            "overall_score": overall,
            "passed": overall >= 0.7 and dimensions["safety_compliance"] == 1.0,
            "dimensions": dimensions,
        }


class PromptOptimizer:
    """Advanced prompt analyzer with ambiguity, contradiction, and score breakdown."""

    AMBIGUOUS_TERMS = ("maybe", "somehow", "stuff", "things", "etc", "probably", "nice", "good")
    CONTRADICTION_PAIRS: List[Tuple[str, str]] = [
        ("do not modify", "rewrite everything"),
        ("read-only", "write files"),
        ("no tests", "full test coverage"),
        ("skip validation", "strict validation"),
    ]

    def __init__(self, engine: Optional[PromptEngine] = None) -> None:
        self.engine = engine or PromptEngine()

    def analyze(self, prompt_text: str) -> Dict[str, Any]:
        lower = prompt_text.lower()
        issues: List[Dict[str, str]] = []
        suggestions: List[str] = []

        found_ambiguous = [w for w in self.AMBIGUOUS_TERMS if re.search(rf"\b{re.escape(w)}\b", lower)]
        if found_ambiguous:
            issues.append(
                {
                    "type": "ambiguity",
                    "severity": "medium",
                    "detail": f"Ambiguous terms found: {', '.join(found_ambiguous)}",
                }
            )
            suggestions.append("Replace vague qualifiers with concrete, measurable criteria.")

        if not any(k in lower for k in ("context", "existing", "repository", "workspace", "system")):
            issues.append(
                {
                    "type": "missing_context",
                    "severity": "medium",
                    "detail": "No workspace or system context specified.",
                }
            )
            suggestions.append("Specify target files, existing architecture, or runtime context.")

        if not any(k in lower for k in ("output", "deliverable", "return", "format", "json")):
            issues.append(
                {
                    "type": "missing_output_format",
                    "severity": "low",
                    "detail": "Expected output format is not explicitly defined.",
                }
            )
            suggestions.append("Define expected output format and acceptance criteria.")

        if not any(k in lower for k in ("constraint", "must", "never", "preserve", "require")):
            issues.append(
                {
                    "type": "missing_constraints",
                    "severity": "medium",
                    "detail": "No explicit engineering constraints or invariants.",
                }
            )
            suggestions.append("Add explicit constraints (e.g., backward compatibility, tests required).")

        for a, b in self.CONTRADICTION_PAIRS:
            if a in lower and b in lower:
                issues.append(
                    {
                        "type": "contradiction",
                        "severity": "high",
                        "detail": f"Conflicting directives detected: '{a}' vs '{b}'.",
                    }
                )
                suggestions.append(f"Resolve contradiction between '{a}' and '{b}'.")

        quality = self.engine.evaluate_prompt_quality(prompt_text)
        dims = quality["dimensions"]
        score_breakdown = {
            "clarity": round(dims["clarity"] * 100, 1),
            "specificity": round(dims["deterministic_language"] * 100, 1),
            "context_completeness": round(dims["context_provided"] * 100, 1),
            "constraint_coverage": round(dims["constraints_present"] * 100, 1),
            "output_definition": round(dims["output_format"] * 100, 1),
            "verification": round(dims["verification_criteria"] * 100, 1),
        }
        penalty = sum(
            12 if i["severity"] == "high" else 6 if i["severity"] == "medium" else 3
            for i in issues
        )
        raw_score = round(sum(score_breakdown.values()) / len(score_breakdown), 1)
        overall_score = max(0.0, round(raw_score - penalty * 0.5, 1))

        optimized = prompt_text.strip()
        if "Output Format:" not in optimized and "Deliverable:" not in optimized:
            optimized += "\nDeliverable: Verified implementation, tests, and concise change summary."
        if "Verification:" not in optimized:
            optimized += "\nVerification: Run relevant tests and report exact pass/fail output."

        return {
            "original_prompt": prompt_text,
            "overall_score": overall_score,
            "score_breakdown": score_breakdown,
            "issues": issues,
            "detected_problems": issues,
            "suggestions": suggestions,
            "optimized_prompt": optimized,
            "revised_prompt": optimized,
            "explanation_of_changes": suggestions or ["No structural gaps detected."],
        }


class PromptBuilder:
    """Builds structured prompts integrated with EngineeringIntelligenceService."""

    KEBAB_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

    def __init__(
        self,
        registry: Optional[PromptRegistry] = None,
        workspace_root: Optional[Path] = None,
    ) -> None:
        self.registry = registry or PromptRegistry()
        self.workspace_root = (workspace_root or Path.cwd()).resolve()

    def validate_input(
        self,
        *,
        prompt_id: Optional[str] = None,
        name: Optional[str] = None,
        objective: str = "",
        task_category: str = "architecture",
        instructions: Optional[List[str]] = None,
        check_uniqueness: bool = False,
    ) -> Dict[str, Any]:
        errors: List[Dict[str, Any]] = []
        if prompt_id is not None:
            if not self.KEBAB_RE.match(prompt_id):
                errors.append({"field": "prompt_id", "message": "Must be lowercase kebab-case (e.g. my-api-prompt)."})
            elif check_uniqueness and self.registry.get(prompt_id) is not None:
                errors.append({"field": "prompt_id", "message": f"Duplicate prompt_id '{prompt_id}' already exists."})
        if name is not None and len(name.strip()) < 3:
            errors.append({"field": "name", "message": "Name must be at least 3 characters."})
        obj_clean = objective.strip()
        if len(obj_clean) < 10 or len(obj_clean.split()) < 2:
            errors.append({"field": "objective", "message": "Objective must describe a meaningful task (>= 10 chars, >= 2 words)."})
        valid_cats = [c["name"] for c in self.registry.list_categories()]
        if task_category not in valid_cats:
            errors.append({
                "field": "task_category",
                "message": f"Unknown category '{task_category}'.",
                "available_categories": valid_cats,
            })
        if instructions:
            joined = " ".join(instructions).lower()
            for a, b in PromptOptimizer.CONTRADICTION_PAIRS:
                if a in joined and b in joined:
                    errors.append({"field": "instructions", "message": f"Contradictory instructions: '{a}' vs '{b}'."})
        return {"valid": len(errors) == 0, "errors": errors}

    def recommend_agents(self, objective: str, assigned_agents: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        routed = self._route_intelligence(objective)
        try:
            from src.openclone.intelligence.agent_registry import AgentRegistry
            areg = AgentRegistry()
            candidates = assigned_agents if assigned_agents is not None else routed["agents"]
            recs: List[Dict[str, Any]] = []
            for aid in candidates:
                desc = areg.get(aid)
                if desc:
                    recs.append({
                        "agent_id": desc.id,
                        "name": desc.name,
                        "compatible": True,
                        "reason": f"Matched domain '{desc.department}' and capabilities {', '.join(desc.capabilities[:3])}.",
                        "required_skills": list(desc.primary_skills),
                        "responsibilities": desc.role_description,
                        "dependencies": list(desc.dependencies),
                    })
                else:
                    recs.append({
                        "agent_id": aid,
                        "name": aid,
                        "compatible": False,
                        "reason": f"Agent '{aid}' is not registered in AgentRegistry.",
                        "required_skills": [],
                        "responsibilities": "",
                        "dependencies": [],
                    })
            return recs
        except Exception:
            return []

    def _route_intelligence(self, objective: str) -> Dict[str, Any]:
        try:
            from src.openclone.engineering.service import EngineeringIntelligenceService

            svc = EngineeringIntelligenceService(workspace_root=self.workspace_root)
            routing = svc.classify_and_route(objective)
            return {
                "agents": list(routing.get("selected_agents", [])),
                "roles": list(routing.get("primary_roles", [])),
                "skills": list(routing.get("required_skills", [])),
                "confidence": routing.get("confidence", 0.0),
            }
        except Exception:
            return {"agents": [], "roles": [], "skills": [], "confidence": 0.0}

    def build(
        self,
        objective: str,
        domain: str = "engineering",
        task_category: str = "architecture",
        context: str = "",
        constraints: Optional[List[str]] = None,
        instructions: Optional[List[str]] = None,
        expected_output: str = "Verified code changes and test output.",
        prompt_id: Optional[str] = None,
        name: Optional[str] = None,
        register: bool = False,
        strict: bool = False,
        assigned_agents: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if PromptEngine.UNSAFE_INJECTION_RE.search(objective + " " + context):
            raise ValueError("Unsafe prompt injection detected while building prompt")

        if strict or register:
            val = self.validate_input(
                prompt_id=prompt_id,
                name=name,
                objective=objective,
                task_category=task_category,
                instructions=instructions,
                check_uniqueness=register,
            )
            if not val["valid"]:
                msgs = "; ".join(e["message"] for e in val["errors"])
                raise ValueError(f"Prompt validation failed: {msgs}")

        missing_info: List[str] = []
        if not objective.strip():
            missing_info.append("objective")
        if not context.strip():
            missing_info.append("context")

        routed = self._route_intelligence(objective)
        agent_recs = self.recommend_agents(objective, assigned_agents=assigned_agents)
        if assigned_agents:
            incompatible = [r["agent_id"] for r in agent_recs if not r["compatible"]]
            if incompatible:
                raise ValueError(f"Incompatible or unknown agent(s): {', '.join(incompatible)}")
        effective_constraints = list(constraints or [
            "Preserve existing public APIs and tests.",
            "Do not expose secrets or bypass security checks.",
        ])
        effective_instructions = list(instructions or [
            "Inspect relevant modules before editing.",
            "Implement changes cleanly and verify with automated tests.",
        ])

        pid = prompt_id or f"prompt-{task_category}-{uuid.uuid4().hex[:6]}"
        tpl = PromptTemplate(
            prompt_id=pid,
            name=name or f"{task_category.replace('-', ' ').title()} Prompt",
            template=(
                f"Objective: {objective}\n"
                f"Domain: {domain} | Category: {task_category}\n"
                f"Context: {context or 'Repository workspace'}\n"
                f"Constraints:\n" + "\n".join(f"- {c}" for c in effective_constraints) + "\n"
                f"Instructions:\n" + "\n".join(f"- {i}" for i in effective_instructions) + "\n"
                f"Expected Output: {expected_output}"
            ),
            domain=domain,
            version="1.0.0",
            required_variables=[],
            description=objective[:160],
            task_category=task_category,
            objective=objective,
            context=context,
            constraints=effective_constraints,
            instructions=effective_instructions,
            expected_output=expected_output,
            compatible_agents=routed["agents"],
            required_skills=routed["skills"],
        )
        if register:
            self.registry.register(tpl)

        return {
            "template": tpl,
            "rendered_prompt": tpl.template,
            "missing_info": missing_info,
            "routed_intelligence": routed,
            "agent_recommendations": agent_recs,
        }


class PromptExecutionEngine:
    """Executes structured prompts with safety checks, provider routing, and feedback."""

    def __init__(
        self,
        registry: Optional[PromptRegistry] = None,
        engine: Optional[PromptEngine] = None,
    ) -> None:
        self.registry = registry or PromptRegistry()
        self.engine = engine or PromptEngine(self.registry)
        self.optimizer = PromptOptimizer(self.engine)
        self._execution_log: List[Dict[str, Any]] = []
        self._feedback_log: List[Dict[str, Any]] = []

    def execute(
        self,
        prompt_text_or_id: str,
        variables: Optional[Dict[str, str]] = None,
        provider: str = "local-deterministic",
        timeout_seconds: float = 30.0,
        max_retries: int = 1,
    ) -> Dict[str, Any]:
        start = time.time()
        variables = variables or {}
        tpl = self.registry.get(prompt_text_or_id)
        if tpl is not None:
            rendered = self.engine.render(prompt_text_or_id, variables)
            prompt_id = tpl.prompt_id
            version = tpl.version
        else:
            if self.engine.UNSAFE_INJECTION_RE.search(prompt_text_or_id):
                raise ValueError("Unsafe prompt injection blocked during execution")
            rendered = prompt_text_or_id.format(**variables) if variables else prompt_text_or_id
            prompt_id = "ad-hoc"
            version = "1.0.0"

        analysis = self.optimizer.analyze(rendered)
        output_eval = self.engine.evaluate_prompt_output(rendered)

        if provider != "local-deterministic":
            from src.openclone.intelligence.integration_health import IntegrationHealthService, ProviderHealthStatus
            providers = IntegrationHealthService().check_providers(probe=False)
            match = next((p for p in providers if p["id"] == provider.lower()), None)
            if not match or match["status"] in (
                ProviderHealthStatus.NOT_CONFIGURED.value,
                ProviderHealthStatus.UNAVAILABLE.value,
                ProviderHealthStatus.AUTH_FAILED.value,
            ):
                reason = match["detail"] if match else f"Unknown provider '{provider}'."
                record = {
                    "execution_id": f"exec-{uuid.uuid4().hex[:8]}",
                    "prompt_id": prompt_id,
                    "version": version,
                    "provider": provider,
                    "status": "provider_unavailable",
                    "output": "",
                    "error": f"Provider '{provider}' unavailable: {reason}",
                    "validation": output_eval,
                    "quality_analysis": analysis,
                    "timestamp": time.time(),
                }
                self._execution_log.append(record)
                return record

        # Deterministic execution summary (provider adapter hook for live LLM when configured)
        execution_id = f"exec-{uuid.uuid4().hex[:8]}"
        output_text = (
            f"[provider={provider}] Executed prompt '{prompt_id}' (v{version}). "
            f"QualityScore={analysis['overall_score']}/100."
        )
        duration_ms = round((time.time() - start) * 1000, 2)
        record = {
            "execution_id": execution_id,
            "prompt_id": prompt_id,
            "version": version,
            "provider": provider,
            "timeout_seconds": timeout_seconds,
            "max_retries": max_retries,
            "duration_ms": duration_ms,
            "status": "completed" if output_eval["passed"] else "failed_validation",
            "output": output_text,
            "validation": output_eval,
            "quality_analysis": analysis,
            "timestamp": time.time(),
        }
        self._execution_log.append(record)
        return record

    def record_feedback(
        self,
        execution_id: str,
        rating: int,
        notes: str = "",
    ) -> Dict[str, Any]:
        if rating < 1 or rating > 5:
            raise ValueError("Rating must be between 1 and 5")
        entry = {
            "execution_id": execution_id,
            "rating": rating,
            "notes": notes,
            "timestamp": time.time(),
        }
        self._feedback_log.append(entry)
        return entry

    def get_executions(self) -> List[Dict[str, Any]]:
        return list(self._execution_log)

    def get_feedback(self) -> List[Dict[str, Any]]:
        return list(self._feedback_log)
