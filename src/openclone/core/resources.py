"""Centralized Resource Management Layer for Source, Editable, Frozen, and Installed Modes."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.core.runtime_paths import get_bundle_root, is_frozen


REQUIRED_CONTRACTS = (
    "HANDOFF-CONTRACT.md",
    "REVIEW-CONTRACT.md",
    "WORK-UNIT-CONTRACT.md",
)

REQUIRED_TEMPLATES = (
    "ACCEPTANCE_MATRIX.template.md",
    "AGENTS.template.md",
    "ARCHITECTURE.template.md",
    "BUILD_PROMPT.template.md",
    "CHECKPOINT.template.yaml",
    "DATA_LIFECYCLE.template.md",
    "DECISIONS.template.md",
    "HANDOFF.template.md",
    "IMPLEMENTATION_PLAN.template.md",
    "MEMORY-ENTRY.template.yaml",
    "PROGRESS.template.md",
    "PROJECT-PROFILE.template.yaml",
    "PROJECT.template.md",
    "SECURITY-ASSESSMENT-REPORT.template.md",
    "SECURITY_PLAN.template.md",
    "SESSION-CONTEXT-PACK.template.yaml",
    "SKILL_APPLICATION_REPORT.template.md",
    "SKILL_SELECTION_REPORT.template.md",
    "WORK-UNIT.template.yaml",
)


def _search_roots() -> List[Path]:
    roots: List[Path] = []
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        roots.append(Path(getattr(sys, "_MEIPASS")).resolve())
    if is_frozen():
        roots.append(Path(sys.executable).resolve().parent)
    roots.append(get_bundle_root())
    roots.append(Path(__file__).resolve().parents[3])
    # Deduplicate preserving order
    seen = set()
    uniq: List[Path] = []
    for r in roots:
        if r not in seen:
            seen.add(r)
            uniq.append(r)
    return uniq


def get_worker_contracts_dir() -> Optional[Path]:
    for root in _search_roots():
        for rel in ("framework/workforce/contracts", "src/openclone/workforce/contracts"):
            cand = root / rel
            if cand.is_dir() and all((cand / c).is_file() for c in REQUIRED_CONTRACTS):
                return cand
    for root in _search_roots():
        cand = root / "framework" / "workforce" / "contracts"
        if cand.is_dir():
            return cand
    return None


def get_worker_registry_dir() -> Optional[Path]:
    for root in _search_roots():
        for rel in (
            "src/openclone/workforce/registry/workers",
            "openclone/workforce/registry/workers",
            "framework/workforce/registry/workers",
        ):
            cand = root / rel
            if cand.is_dir() and any(cand.glob("*.json")):
                return cand
    return None


def get_templates_dir() -> Optional[Path]:
    for root in _search_roots():
        for rel in (
            "src/openclone/templates",
            "openclone/templates",
            "framework/templates",
        ):
            cand = root / rel
            if cand.is_dir() and (cand / "PROJECT.template.md").is_file():
                return cand
    return None


def get_blueprints_dir() -> Optional[Path]:
    for root in _search_roots():
        cand = root / "blueprints"
        if cand.is_dir():
            return cand
    return None


def load_worker_definitions() -> List[Dict[str, Any]]:
    wdir = get_worker_registry_dir()
    if not wdir or not wdir.is_dir():
        return []
    workers: List[Dict[str, Any]] = []
    for jp in sorted(wdir.glob("*.json")):
        try:
            data = json.loads(jp.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                workers.append(data)
        except Exception:
            continue
    return workers


def validate_bundled_resources() -> Dict[str, Any]:
    contracts_dir = get_worker_contracts_dir()
    workers_dir = get_worker_registry_dir()
    templates_dir = get_templates_dir()
    blueprints_dir = get_blueprints_dir()

    missing_contracts = (
        [c for c in REQUIRED_CONTRACTS if not (contracts_dir / c).is_file()]
        if contracts_dir
        else list(REQUIRED_CONTRACTS)
    )
    worker_files = sorted(workers_dir.glob("*.json")) if workers_dir else []
    missing_templates = (
        [t for t in REQUIRED_TEMPLATES if not (templates_dir / t).is_file()]
        if templates_dir
        else list(REQUIRED_TEMPLATES)
    )
    ok = (
        contracts_dir is not None
        and not missing_contracts
        and workers_dir is not None
        and len(worker_files) >= 70
        and templates_dir is not None
        and not missing_templates
    )
    return {
        "ok": ok,
        "contracts_dir": str(contracts_dir) if contracts_dir else None,
        "missing_contracts": missing_contracts,
        "workers_dir": str(workers_dir) if workers_dir else None,
        "worker_count": len(worker_files),
        "templates_dir": str(templates_dir) if templates_dir else None,
        "template_count": len(list(templates_dir.glob("*"))) if templates_dir else 0,
        "missing_templates": missing_templates,
        "blueprints_dir": str(blueprints_dir) if blueprints_dir else None,
    }
