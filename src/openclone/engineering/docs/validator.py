"""Canonical Document Validator for OpenClone Architecture Documentation."""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.engineering.docs.models import CanonicalDocType, DocValidationResult

logger = logging.getLogger("openclone.engineering.docs.validator")

# Default schema mapping relative to repository root
SCHEMA_MAPPINGS = {
    CanonicalDocType.PRD: "framework/schemas/prd.schema.json",
    CanonicalDocType.TRD: "framework/schemas/architecture.schema.json",
    CanonicalDocType.DESIGN: "framework/schemas/design.schema.json",
    CanonicalDocType.ARCHITECTURE: "framework/schemas/architecture.schema.json",
    CanonicalDocType.DATABASE: "framework/schemas/database.schema.json",
    CanonicalDocType.API: "framework/schemas/api.schema.json",
}

# Mandatory markdown headings expected for each canonical document
REQUIRED_HEADINGS = {
    CanonicalDocType.PRD: [
        r"##\s+(?:1\.\s+)?(?:Project\s+)?Overview",
        r"##\s+(?:2\.\s+)?User\s+Personas",
        r"##\s+(?:3\.\s+)?Functional\s+Requirements",
        r"##\s+(?:4\.\s+)?Non-Functional\s+Requirements",
    ],
    CanonicalDocType.TRD: [
        r"##\s+(?:1\.\s+)?(?:Technical\s+Overview|Architecture\s+Pattern|System\s+Topology)",
        r"##\s+(?:2\.\s+)?Tech\s+Stack",
        r"##\s+(?:3\.\s+)?(?:C4\s+(?:Model|Diagrams)|System\s+Components|Architecture)",
        r"##\s+(?:4\.\s+)?(?:Boundaries|Modular\s+Decomposition|Technical\s+Requirements)",
    ],
    CanonicalDocType.DESIGN: [
        r"##\s+(?:1\.\s+)?Design\s+Tokens",
        r"##\s+(?:2\.\s+)?Typography",
        r"##\s+(?:3\.\s+)?(?:Spatial\s+Grid|Layout)",
        r"##\s+(?:4\.\s+)?Accessibility",
    ],
    CanonicalDocType.ARCHITECTURE: [
        r"##\s+(?:1\.\s+)?(?:System\s+Topology|Architecture\s+Pattern)",
        r"##\s+(?:2\.\s+)?Tech\s+Stack",
        r"##\s+(?:3\.\s+)?C4\s+(?:Model|Diagrams)",
        r"##\s+(?:4\.\s+)?(?:Boundaries|Modular\s+Decomposition)",
    ],
    CanonicalDocType.DATABASE: [
        r"##\s+(?:1\.\s+)?(?:Database\s+Engine|Entities)",
        r"##\s+(?:2\.\s+)?(?:Schema|Tables)",
        r"##\s+(?:3\.\s+)?(?:Indexes|Constraints)",
    ],
    CanonicalDocType.API: [
        r"##\s+(?:1\.\s+)?(?:API\s+Overview|Authentication)",
        r"##\s+(?:2\.\s+)?Endpoints",
        r"##\s+(?:3\.\s+)?Error\s+(?:Codes|Taxonomy)",
    ],
    CanonicalDocType.AGENTS: [
        r"##\s+(?:1\.\s+)?Agent\s+Roster",
        r"##\s+(?:2\.\s+)?Permissions\s+and\s+Boundaries",
    ],
}


class CanonicalDocumentValidator:
    """Validates markdown documents against OpenClone structural and schema rules."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = (workspace_root or Path.cwd()).resolve()

    def validate_file(self, file_path: Path, doc_type: Optional[CanonicalDocType] = None) -> DocValidationResult:
        """Validate an individual canonical markdown document."""
        resolved_path = (self.workspace_root / file_path) if not file_path.is_absolute() else file_path
        
        # Infer doc type if omitted
        inferred_type = doc_type or self._infer_doc_type(resolved_path.name)
        if not inferred_type:
            return DocValidationResult(
                doc_type=CanonicalDocType.PRD,
                file_path=resolved_path,
                is_valid=False,
                errors=[f"Cannot infer canonical document type from filename: {resolved_path.name}"],
            )

        if not resolved_path.is_file():
            return DocValidationResult(
                doc_type=inferred_type,
                file_path=resolved_path,
                is_valid=False,
                errors=[f"Canonical document does not exist: {resolved_path}"],
            )

        content = resolved_path.read_text(encoding="utf-8", errors="ignore")
        errors: List[str] = []
        warnings: List[str] = []
        metadata: Dict[str, Any] = {}

        # 1. Check mandatory headings
        required_patterns = REQUIRED_HEADINGS.get(inferred_type, [])
        for pattern in required_patterns:
            if not re.search(pattern, content, re.IGNORECASE):
                errors.append(f"Missing mandatory section matching pattern: {pattern}")

        # 2. Extract domain-specific metadata & checks
        if inferred_type == CanonicalDocType.PRD:
            metadata = self._extract_prd_metadata(content, errors, warnings)
        elif inferred_type in (CanonicalDocType.ARCHITECTURE, CanonicalDocType.TRD):
            metadata = self._extract_architecture_metadata(content, errors, warnings)
        elif inferred_type == CanonicalDocType.DESIGN:
            metadata = self._extract_design_metadata(content, errors, warnings)
        elif inferred_type == CanonicalDocType.DATABASE:
            metadata = self._extract_database_metadata(content, errors, warnings)
        elif inferred_type == CanonicalDocType.API:
            metadata = self._extract_api_metadata(content, errors, warnings)
        elif inferred_type == CanonicalDocType.AGENTS:
            metadata = self._extract_agents_metadata(content, errors, warnings)

        return DocValidationResult(
            doc_type=inferred_type,
            file_path=resolved_path,
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            extracted_metadata=metadata,
        )

    def validate_workspace_canonical_documents(self, custom_locations: Optional[Dict[CanonicalDocType, Path]] = None) -> Dict[str, DocValidationResult]:
        """Validate all canonical documents for a project (prioritizing docs/ folder, fallback to root)."""
        results: Dict[str, DocValidationResult] = {}
        locations = custom_locations or {}

        for doc_type in CanonicalDocType:
            path = locations.get(doc_type)
            if not path:
                docs_file = self.workspace_root / "docs" / doc_type.value
                root_file = self.workspace_root / doc_type.value
                path = docs_file if docs_file.is_file() else (root_file if root_file.is_file() else docs_file)
            results[doc_type.value] = self.validate_file(path, doc_type=doc_type)

        return results

    def validate_all(self, custom_locations: Optional[Dict[CanonicalDocType, Path]] = None) -> Dict[str, DocValidationResult]:
        """Convenience alias for validate_workspace_canonical_documents."""
        return self.validate_workspace_canonical_documents(custom_locations=custom_locations)

    def _infer_doc_type(self, filename: str) -> Optional[CanonicalDocType]:
        name_lower = filename.lower()
        if "trd" in name_lower or "technical_requirements" in name_lower:
            return CanonicalDocType.TRD
        if "prd" in name_lower or "requirements" in name_lower:
            return CanonicalDocType.PRD
        if "design" in name_lower or "ui" in name_lower:
            return CanonicalDocType.DESIGN
        if "arch" in name_lower:
            return CanonicalDocType.ARCHITECTURE
        if "data" in name_lower or "db" in name_lower:
            return CanonicalDocType.DATABASE
        if "api" in name_lower:
            return CanonicalDocType.API
        if "agent" in name_lower:
            return CanonicalDocType.AGENTS
        return None

    def _extract_prd_metadata(self, content: str, errors: List[str], warnings: List[str]) -> Dict[str, Any]:
        fr_matches = re.findall(r"\b(FR-[0-9]{3,})[:\s*]+([^\n]+)", content)
        nfr_matches = re.findall(r"\b(NFR-[0-9]{3,})[:\s*]+([^\n]+)", content)

        if not fr_matches:
            errors.append("PRD contains zero identifiable Functional Requirements (expected 'FR-001: ...')")

        return {
            "functional_requirements_count": len(fr_matches),
            "functional_requirements": [{"id": m[0], "title": m[1].strip()} for m in fr_matches],
            "non_functional_requirements_count": len(nfr_matches),
            "non_functional_requirements": [{"id": m[0], "title": m[1].strip()} for m in nfr_matches],
        }

    def _extract_design_metadata(self, content: str, errors: List[str], warnings: List[str]) -> Dict[str, Any]:
        has_8pt = bool(re.search(r"\b8(?:px|pt)\b", content, re.IGNORECASE))
        has_contrast = bool(re.search(r"\b(?:4\.5:1|7:1|wcag)\b", content, re.IGNORECASE))
        colors = re.findall(r"#(?:[0-9a-fA-F]{3}){1,2}\b", content)

        if not has_8pt:
            warnings.append("DESIGN.md does not explicitly reference the Taste Skill 8pt baseline grid standard")
        if not has_contrast:
            warnings.append("DESIGN.md does not specify WCAG contrast ratios")

        return {
            "taste_skill_compliant": has_8pt and has_contrast,
            "color_tokens_found": len(colors),
            "colors": list(set(colors)),
        }

    def _extract_architecture_metadata(self, content: str, errors: List[str], warnings: List[str]) -> Dict[str, Any]:
        mermaid_blocks = re.findall(r"```mermaid([\s\S]*?)```", content)
        adrs = re.findall(r"(ADR-[0-9]{3,})[:\s]+([^\n]+)", content)

        if not mermaid_blocks:
            warnings.append("ARCHITECTURE.md lacks Mermaid C4 architecture diagrams")

        return {
            "mermaid_diagrams_count": len(mermaid_blocks),
            "adrs_found": len(adrs),
            "adrs": [{"id": a[0], "title": a[1].strip()} for a in adrs],
        }

    def _extract_database_metadata(self, content: str, errors: List[str], warnings: List[str]) -> Dict[str, Any]:
        tables = re.findall(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z0-9_]+)", content, re.IGNORECASE)
        indexes = re.findall(r"CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z0-9_]+)", content, re.IGNORECASE)

        return {
            "tables_defined": list(set(tables)),
            "indexes_defined": list(set(indexes)),
        }

    def _extract_api_metadata(self, content: str, errors: List[str], warnings: List[str]) -> Dict[str, Any]:
        endpoints = re.findall(r"(GET|POST|PUT|PATCH|DELETE)\s+([/a-zA-Z0-9_{}-]+)", content)

        if not endpoints:
            warnings.append("API.md contains zero identifiable HTTP endpoint signatures")

        return {
            "endpoints_count": len(endpoints),
            "endpoints": [{"method": e[0], "path": e[1]} for e in endpoints],
        }

    def _extract_agents_metadata(self, content: str, errors: List[str], warnings: List[str]) -> Dict[str, Any]:
        roles = re.findall(r"@agent:([a-zA-Z0-9_-]+)", content)

        return {
            "agents_declared": list(set(roles)),
        }
