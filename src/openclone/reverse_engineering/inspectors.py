"""Polyglot Domain Inspectors for Reverse Engineering."""
from __future__ import annotations

import ast
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from src.openclone.reverse_engineering.models import (
    ApiEndpoint,
    DependencyItem,
    EntityModel,
    EvidenceRef,
    EvidenceType,
    SecurityFinding,
    SymbolInfo,
)


IGNORED_DIRS = {
    ".git", ".svn", ".hg", "node_modules", "venv", ".venv", "env",
    "__pycache__", ".pytest_cache", ".aisdf", ".openclone", "dist", "build",
}

LANGUAGE_EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".rs": "rust",
    ".sql": "sql",
    ".java": "java",
    ".cs": "csharp",
    ".rb": "ruby",
    ".php": "php",
    ".html": "html",
    ".css": "css",
}


class RepositoryInspector:
    """Inspects filesystem tree, file counts, and languages under strict path confinement."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def inspect(self) -> Dict[str, Any]:
        files_by_lang: Dict[str, int] = {}
        loc_by_lang: Dict[str, int] = {}
        total_files = 0
        total_loc = 0
        all_files: List[Path] = []

        if not self.root.exists() or not self.root.is_dir():
            return {
                "total_files": 0,
                "total_loc": 0,
                "languages": {},
                "files": [],
            }

        for p in self.root.rglob("*"):
            if not p.is_file():
                continue
            # Path confinement check
            try:
                resolved = p.resolve()
                if self.root not in resolved.parents and resolved != self.root:
                    continue
            except Exception:
                continue

            if any(part in IGNORED_DIRS for part in p.parts):
                continue

            total_files += 1
            all_files.append(p)
            ext = p.suffix.lower()
            lang = LANGUAGE_EXTENSIONS.get(ext, "other")
            files_by_lang[lang] = files_by_lang.get(lang, 0) + 1

            try:
                # File size safety threshold (skip files > 2MB for LOC count)
                if p.stat().st_size <= 2 * 1024 * 1024:
                    lines = len(p.read_text(encoding="utf-8", errors="replace").splitlines())
                    total_loc += lines
                    loc_by_lang[lang] = loc_by_lang.get(lang, 0) + lines
            except Exception:
                pass

        return {
            "total_files": total_files,
            "total_loc": total_loc,
            "languages": loc_by_lang,
            "files": all_files,
        }


class ManifestInspector:
    """Extracts direct dependencies across Python, Node.js, Rust, and Go ecosystems."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def inspect(self) -> List[DependencyItem]:
        deps: List[DependencyItem] = []

        # 1. Python: pyproject.toml
        pyproject = self.root / "pyproject.toml"
        if pyproject.is_file():
            try:
                content = pyproject.read_text(encoding="utf-8")
                # Look for dependencies = [...]
                in_deps = False
                for line in content.splitlines():
                    trimmed = line.strip()
                    if trimmed.startswith("dependencies = ["):
                        in_deps = True
                        continue
                    if in_deps:
                        if trimmed.startswith("]"):
                            in_deps = False
                            continue
                        dep_str = trimmed.strip('",\'')
                        if dep_str and not dep_str.startswith("#"):
                            m = re.match(r"^([a-zA-Z0-9_\-\.]+)([<>=!~].*)?$", dep_str)
                            name = m.group(1) if m else dep_str
                            constraint = m.group(2) if m and m.group(2) else "*"
                            deps.append(DependencyItem(
                                name=name,
                                version_constraint=constraint,
                                ecosystem="python",
                                evidence=EvidenceRef(EvidenceType.DEPENDENCY_MANIFEST, str(pyproject.relative_to(self.root))),
                            ))
            except Exception:
                pass

        # 2. Python: requirements.txt
        reqs = self.root / "requirements.txt"
        if reqs.is_file():
            try:
                for line in reqs.read_text(encoding="utf-8").splitlines():
                    t = line.strip()
                    if t and not t.startswith("#") and not t.startswith("-"):
                        m = re.match(r"^([a-zA-Z0-9_\-\.]+)([<>=!~].*)?$", t)
                        name = m.group(1) if m else t
                        constraint = m.group(2) if m and m.group(2) else "*"
                        deps.append(DependencyItem(
                            name=name,
                            version_constraint=constraint,
                            ecosystem="python",
                            evidence=EvidenceRef(EvidenceType.DEPENDENCY_MANIFEST, str(reqs.relative_to(self.root))),
                        ))
            except Exception:
                pass

        # 3. Node.js: package.json
        pkg_json = self.root / "package.json"
        if pkg_json.is_file():
            try:
                data = json.loads(pkg_json.read_text(encoding="utf-8"))
                for k, v in data.get("dependencies", {}).items():
                    deps.append(DependencyItem(
                        name=k,
                        version_constraint=str(v),
                        ecosystem="npm",
                        is_dev=False,
                        evidence=EvidenceRef(EvidenceType.DEPENDENCY_MANIFEST, str(pkg_json.relative_to(self.root))),
                    ))
                for k, v in data.get("devDependencies", {}).items():
                    deps.append(DependencyItem(
                        name=k,
                        version_constraint=str(v),
                        ecosystem="npm",
                        is_dev=True,
                        evidence=EvidenceRef(EvidenceType.DEPENDENCY_MANIFEST, str(pkg_json.relative_to(self.root))),
                    ))
            except Exception:
                pass

        # 4. Rust: Cargo.toml
        cargo = self.root / "Cargo.toml"
        if cargo.is_file():
            try:
                in_deps = False
                for line in cargo.read_text(encoding="utf-8").splitlines():
                    t = line.strip()
                    if t.startswith("[dependencies]"):
                        in_deps = True
                        continue
                    if t.startswith("[") and in_deps:
                        in_deps = False
                    if in_deps and "=" in t:
                        parts = t.split("=", 1)
                        deps.append(DependencyItem(
                            name=parts[0].strip(),
                            version_constraint=parts[1].strip().strip('"\''),
                            ecosystem="cargo",
                            evidence=EvidenceRef(EvidenceType.DEPENDENCY_MANIFEST, str(cargo.relative_to(self.root))),
                        ))
            except Exception:
                pass

        # 5. Go: go.mod
        go_mod = self.root / "go.mod"
        if go_mod.is_file():
            try:
                in_require = False
                for line in go_mod.read_text(encoding="utf-8").splitlines():
                    t = line.strip()
                    if t.startswith("require ("):
                        in_require = True
                        continue
                    if in_require and t.startswith(")"):
                        in_require = False
                        continue
                    if (in_require and t and not t.startswith("//")) or t.startswith("require "):
                        clean = t.replace("require", "").strip()
                        parts = clean.split()
                        if len(parts) >= 2:
                            deps.append(DependencyItem(
                                name=parts[0],
                                version_constraint=parts[1],
                                ecosystem="go",
                                evidence=EvidenceRef(EvidenceType.DEPENDENCY_MANIFEST, str(go_mod.relative_to(self.root))),
                            ))
            except Exception:
                pass

        # 6. Java: pom.xml
        pom = self.root / "pom.xml"
        if pom.is_file():
            try:
                import xml.etree.ElementTree as ET
                tree = ET.fromstring(pom.read_text(encoding="utf-8"))
                ns = ""
                if tree.tag.startswith("{"):
                    ns = tree.tag.split("}")[0] + "}"
                for dep in tree.findall(f".//{ns}dependency"):
                    gid = dep.find(f"{ns}groupId")
                    aid = dep.find(f"{ns}artifactId")
                    ver = dep.find(f"{ns}version")
                    if aid is not None and aid.text:
                        name = f"{gid.text}:{aid.text}" if gid is not None and gid.text else aid.text
                        constraint = ver.text if ver is not None and ver.text else "*"
                        deps.append(DependencyItem(
                            name=name,
                            version_constraint=constraint,
                            ecosystem="maven",
                            evidence=EvidenceRef(EvidenceType.DEPENDENCY_MANIFEST, str(pom.relative_to(self.root))),
                        ))
            except Exception:
                pass

        return deps


class AstInspector:
    """Performs deep AST symbol extraction and cyclomatic complexity analysis."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def inspect(self, files: List[Path]) -> List[SymbolInfo]:
        symbols: List[SymbolInfo] = []

        for p in files:
            rel_path = str(p.relative_to(self.root).as_posix()) if self.root in p.parents else p.name
            ext = p.suffix.lower()

            if ext == ".py":
                symbols.extend(self._parse_python(p, rel_path))
            elif ext in (".js", ".jsx", ".ts", ".tsx"):
                symbols.extend(self._parse_javascript_typescript(p, rel_path))

        return symbols

    def _parse_python(self, p: Path, rel_path: str) -> List[SymbolInfo]:
        results: List[SymbolInfo] = []
        try:
            content = p.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(content, filename=str(p))

            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # Compute function complexity
                    complexity = 1
                    for sub in ast.walk(node):
                        if isinstance(sub, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With)):
                            complexity += 1
                    params = [a.arg for a in node.args.args]
                    doc = ast.get_docstring(node)
                    results.append(SymbolInfo(
                        name=node.name,
                        symbol_type="function",
                        path=rel_path,
                        line_start=node.lineno,
                        line_end=getattr(node, "end_lineno", node.lineno),
                        complexity=complexity,
                        parameters=params,
                        docstring=doc,
                    ))
                elif isinstance(node, ast.ClassDef):
                    results.append(SymbolInfo(
                        name=node.name,
                        symbol_type="class",
                        path=rel_path,
                        line_start=node.lineno,
                        line_end=getattr(node, "end_lineno", node.lineno),
                        complexity=1,
                        parameters=[getattr(b, "id", "") for b in node.bases if hasattr(b, "id")],
                        docstring=ast.get_docstring(node),
                    ))
        except Exception:
            pass
        return results

    def _parse_javascript_typescript(self, p: Path, rel_path: str) -> List[SymbolInfo]:
        results: List[SymbolInfo] = []
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            for i, line in enumerate(lines, 1):
                t = line.strip()
                # Class detection
                class_m = re.match(r"^(?:export\s+)?class\s+([A-Za-z0-9_]+)", t)
                if class_m:
                    results.append(SymbolInfo(
                        name=class_m.group(1),
                        symbol_type="class",
                        path=rel_path,
                        line_start=i,
                        line_end=i,
                    ))
                # Function detection
                fn_m = re.match(r"^(?:export\s+)?(?:async\s+)?function\s+([A-Za-z0-9_]+)\s*\((.*?)\)", t)
                if fn_m:
                    results.append(SymbolInfo(
                        name=fn_m.group(1),
                        symbol_type="function",
                        path=rel_path,
                        line_start=i,
                        line_end=i,
                        parameters=[x.strip() for x in fn_m.group(2).split(",") if x.strip()],
                    ))
        except Exception:
            pass
        return results


class DataModelInspector:
    """Discovers database schemas from SQL DDL and ORM definitions."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def inspect(self, files: List[Path]) -> List[EntityModel]:
        entities: List[EntityModel] = []

        for p in files:
            rel = str(p.relative_to(self.root).as_posix()) if self.root in p.parents else p.name
            ext = p.suffix.lower()

            # 1. SQL DDL files
            if ext == ".sql":
                try:
                    content = p.read_text(encoding="utf-8", errors="replace")
                    matches = re.finditer(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-zA-Z0-9_\.\"]+)\s*\((.*?)\);", content, re.IGNORECASE | re.DOTALL)
                    for m in matches:
                        t_name = m.group(1).replace('"', '').split('.')[-1]
                        body = m.group(2)
                        cols = []
                        fks = []
                        pk = None
                        for col_def in body.split(","):
                            clean_col = col_def.strip()
                            if clean_col and not clean_col.upper().startswith(("PRIMARY KEY", "FOREIGN KEY", "CONSTRAINT", "INDEX")):
                                col_name = clean_col.split()[0].replace('"', '')
                                cols.append(col_name)
                                if "PRIMARY KEY" in clean_col.upper():
                                    pk = col_name
                        # Extract foreign keys
                        fk_matches = re.finditer(r"FOREIGN\s+KEY\s*\(\s*([a-zA-Z0-9_\"]+)\s*\)\s*REFERENCES\s+([a-zA-Z0-9_\"]+)\s*\(\s*([a-zA-Z0-9_\"]+)\s*\)", body, re.IGNORECASE)
                        for fkm in fk_matches:
                            fks.append({
                                "column": fkm.group(1).replace('"', ''),
                                "target_table": fkm.group(2).replace('"', ''),
                                "target_column": fkm.group(3).replace('"', ''),
                            })
                        entities.append(EntityModel(
                            name=t_name,
                            columns=cols,
                            primary_key=pk,
                            foreign_keys=fks,
                            relationships=fks,
                            source_path=rel,
                            orm_type="raw_sql",
                        ))
                except Exception:
                    pass

            # 2. Python ORM: SQLAlchemy / Django
            elif ext == ".py":
                try:
                    content = p.read_text(encoding="utf-8", errors="replace")
                    if "Base" in content or "models.Model" in content:
                        tree = ast.parse(content)
                        for node in ast.walk(tree):
                            if isinstance(node, ast.ClassDef):
                                base_names = [getattr(b, "id", getattr(b, "attr", "")) for b in node.bases]
                                if any(b in ("Base", "Model", "DeclarativeBase") for b in base_names):
                                    cols = []
                                    fks = []
                                    pk = None
                                    for item in node.body:
                                        if isinstance(item, ast.Assign):
                                            for target in item.targets:
                                                if isinstance(target, ast.Name):
                                                    cols.append(target.id)
                                                    unparsed = ast.unparse(item.value)
                                                    if "primary_key=True" in unparsed:
                                                        pk = target.id
                                                    if "ForeignKey(" in unparsed:
                                                        fk_m = re.search(r"ForeignKey\(['\"]([^'\"]+)['\"]\)", unparsed)
                                                        if fk_m:
                                                            parts = fk_m.group(1).split(".")
                                                            fks.append({
                                                                "column": target.id,
                                                                "target_table": parts[0],
                                                                "target_column": parts[1] if len(parts) > 1 else "id",
                                                            })
                                    entities.append(EntityModel(
                                        name=node.name,
                                        columns=cols,
                                        primary_key=pk,
                                        foreign_keys=fks,
                                        relationships=fks,
                                        source_path=rel,
                                        orm_type="sqlalchemy/django",
                                    ))
                except Exception:
                    pass

        return entities


class ApiRouteInspector:
    """Discovers REST endpoints from web frameworks (FastAPI, Flask, Express)."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def inspect(self, files: List[Path]) -> List[ApiEndpoint]:
        endpoints: List[ApiEndpoint] = []

        for p in files:
            rel = str(p.relative_to(self.root).as_posix()) if self.root in p.parents else p.name
            ext = p.suffix.lower()

            if ext == ".py":
                try:
                    content = p.read_text(encoding="utf-8", errors="replace")
                    # FastAPI / Flask decorator pattern: @app.get("/path") or @router.post("/path")
                    pattern = re.compile(r"@(?:app|router|blueprint)\.(get|post|put|delete|patch|options)\s*\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
                    lines = content.splitlines()
                    for i, line in enumerate(lines, 1):
                        m = pattern.search(line)
                        if m:
                            verb = m.group(1).upper()
                            route = m.group(2)
                            # Inspect surrounding lines for handler and auth hints
                            handler = "anonymous"
                            auth_req = any(tok in line.lower() for tok in ("depends(", "auth", "jwt", "token", "login_required", "permission"))
                            for j in range(i, min(i + 6, len(lines))):
                                sig_line = lines[j].strip()
                                if any(tok in sig_line.lower() for tok in ("depends(", "current_user", "auth", "permission")):
                                    auth_req = True
                                fn_m = re.match(r"^(?:async\s+)?def\s+([a-zA-Z0-9_]+)", sig_line)
                                if fn_m and handler == "anonymous":
                                    handler = fn_m.group(1)
                            endpoints.append(ApiEndpoint(
                                method=verb,
                                path=route,
                                handler_name=handler,
                                auth_required=auth_req,
                                line_number=i,
                                source_path=rel,
                            ))
                except Exception:
                    pass

            elif ext in (".js", ".ts"):
                try:
                    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
                    # Express pattern: app.get('/path', handler) or router.post('/path', handler)
                    pattern = re.compile(r"(?:app|router)\.(get|post|put|delete|patch)\s*\(\s*['\"]([^'\"]+)['\"]", re.IGNORECASE)
                    for i, line in enumerate(lines, 1):
                        m = pattern.search(line)
                        if m:
                            endpoints.append(ApiEndpoint(
                                method=m.group(1).upper(),
                                path=m.group(2),
                                handler_name="express_handler",
                                line_number=i,
                                source_path=rel,
                            ))
                except Exception:
                    pass

        return endpoints


class SecurityInspector:
    """Discovers hardcoded credentials and security vulnerabilities."""

    SECRET_PATTERNS = [
        (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS Access Key ID"),
        (re.compile(r"ghp_[A-Za-z0-9]{36}"), "GitHub Personal Access Token"),
        (re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "OpenAI Secret Key"),
        (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "Private Key Header"),
        (re.compile(r"(?i)\b(password|secret|token)\s*=\s*['\"][A-Za-z0-9_@#$%^&*!-]{8,}['\"]"), "Hardcoded Secret String"),
    ]
    UNSAFE_PATTERNS = [
        (re.compile(r"subprocess\.[a-zA-Z_]+\(.*shell\s*=\s*True"), "HIGH", "Unsafe subprocess execution with shell=True"),
        (re.compile(r"(?<!\.)\b(?:eval|exec)\s*\("), "HIGH", "Dynamic code execution via eval()/exec()"),
        (re.compile(r"verify\s*=\s*False"), "HIGH", "TLS certificate verification disabled (verify=False)"),
        (re.compile(r"(?i)(?:SELECT|INSERT|UPDATE|DELETE)\b.*\{[a-zA-Z0-9_.]+\}"), "HIGH", "Potential f-string SQL query interpolation"),
    ]

    def __init__(self, root: Path):
        self.root = root.resolve()

    def inspect(self, files: List[Path]) -> List[SecurityFinding]:
        findings: List[SecurityFinding] = []
        finding_count = 1

        for p in files:
            rel = str(p.relative_to(self.root).as_posix()) if self.root in p.parents else p.name
            try:
                lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
                for i, line in enumerate(lines, 1):
                    # Check for plaintext secrets
                    for pat, desc in self.SECRET_PATTERNS:
                        if pat.search(line):
                            findings.append(SecurityFinding(
                                finding_id=f"SEC-{finding_count:03d}",
                                severity="CRITICAL",
                                description=f"Confirmed Plaintext Secret: {desc}",
                                path=rel,
                                line=i,
                                is_confirmed_vulnerability=True,
                                evidence_type=EvidenceType.SOURCE_CODE_EVIDENCE,
                            ))
                            finding_count += 1
                    # Check unsafe execution / config patterns in code files
                    if p.suffix.lower() in (".py", ".js", ".ts", ".jsx", ".tsx"):
                        for pat, sev, desc in self.UNSAFE_PATTERNS:
                            if pat.search(line):
                                findings.append(SecurityFinding(
                                    finding_id=f"SEC-{finding_count:03d}",
                                    severity=sev,
                                    description=f"Security Risk: {desc}",
                                    path=rel,
                                    line=i,
                                    is_confirmed_vulnerability=False,
                                    evidence_type=EvidenceType.SOURCE_CODE_EVIDENCE,
                                ))
                                finding_count += 1
            except Exception:
                pass

        return findings


class ArchitectureGraphInspector:
    """Extracts Python import graphs, call relationships, dead-code candidates, duplicates, and project metadata."""

    def __init__(self, root: Path):
        self.root = root.resolve()

    def inspect(self, files: List[Path], symbols: List[SymbolInfo]) -> Dict[str, Any]:
        import hashlib

        import_graph: Dict[str, List[str]] = {}
        call_relationships: Dict[str, List[str]] = {}
        defined_funcs: Dict[str, str] = {}
        called_names: Set[str] = set()
        block_hashes: Dict[str, List[str]] = {}

        for p in files:
            if p.suffix.lower() != ".py":
                continue
            rel = str(p.relative_to(self.root).as_posix()) if self.root in p.parents else p.name
            try:
                source = p.read_text(encoding="utf-8", errors="replace")
                tree = ast.parse(source, filename=str(p))
            except Exception:
                continue

            imports: List[str] = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imports.append(node.module)
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    defined_funcs[f"{rel}:{node.name}"] = node.name
                    callees: List[str] = []
                    for sub in ast.walk(node):
                        if isinstance(sub, ast.Call):
                            if isinstance(sub.func, ast.Name):
                                callees.append(sub.func.id)
                                called_names.add(sub.func.id)
                            elif isinstance(sub.func, ast.Attribute):
                                callees.append(sub.func.attr)
                                called_names.add(sub.func.attr)
                    if callees:
                        call_relationships[f"{rel}:{node.name}"] = sorted(set(callees))
                    body_dump = ast.dump(ast.Module(body=node.body, type_ignores=[]))
                    if len(node.body) >= 3:
                        bh = hashlib.sha256(body_dump.encode("utf-8")).hexdigest()[:12]
                        block_hashes.setdefault(bh, []).append(f"{rel}:{node.name}")
                elif isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        called_names.add(node.func.id)
                    elif isinstance(node.func, ast.Attribute):
                        called_names.add(node.func.attr)

            if imports:
                import_graph[rel] = sorted(set(imports))

        dead_code_candidates = [
            fqname for fqname, fname in defined_funcs.items()
            if not fname.startswith("__")
            and fname not in ("main", "run", "setUp", "tearDown")
            and not fname.startswith("test_")
            and fname not in called_names
            and not any(fqname.startswith(r) for r in ("app", "routes"))
        ][:50]

        duplicate_blocks = [
            {"hash": h, "occurrences": refs}
            for h, refs in block_hashes.items()
            if len(refs) > 1
        ]

        migrations_detected = [
            str(p.relative_to(self.root).as_posix()) if self.root in p.parents else p.name
            for p in files
            if ("migration" in str(p).lower() or "alembic" in str(p).lower() or p.suffix.lower() == ".sql")
        ]

        entrypoints = [
            str(p.relative_to(self.root).as_posix()) if self.root in p.parents else p.name
            for p in files
            if p.name in ("main.py", "app.py", "aisdf.py", "cli.py", "__main__.py", "server.js", "index.ts", "index.tsx")
        ]

        build_configs = [
            str(p.relative_to(self.root).as_posix()) if self.root in p.parents else p.name
            for p in files
            if p.name in ("pyproject.toml", "setup.py", "requirements.txt", "package.json", "tsconfig.json", "Dockerfile", "Makefile", "go.mod", "Cargo.toml", "pom.xml")
        ]

        package_managers: List[str] = []
        names_set = {Path(bc).name for bc in build_configs}
        if {"pyproject.toml", "requirements.txt", "setup.py"} & names_set:
            package_managers.append("pip/python")
        if "package.json" in names_set:
            package_managers.append("npm/node")
        if "go.mod" in names_set:
            package_managers.append("go-modules")
        if "Cargo.toml" in names_set:
            package_managers.append("cargo")
        if "pom.xml" in names_set:
            package_managers.append("maven")

        return {
            "import_graph": import_graph,
            "call_relationships": call_relationships,
            "dead_code_candidates": dead_code_candidates,
            "duplicate_blocks": duplicate_blocks,
            "migrations_detected": migrations_detected,
            "entrypoints": entrypoints,
            "build_configs": build_configs,
            "package_managers": package_managers,
        }


class PerformanceInspector:
    """Static performance hotspot inspector (oversized files and blocking I/O in async functions)."""

    def __init__(self, root: Path):
        self.root = root

    def inspect(self, files: List[Path]) -> List[Dict[str, Any]]:
        hotspots: List[Dict[str, Any]] = []
        for p in files:
            if p.suffix != ".py":
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            rel = p.relative_to(self.root).as_posix()
            lines = text.splitlines()
            if len(lines) > 600:
                hotspots.append({
                    "category": "performance_hotspot",
                    "title": f"Oversized Python Module ({len(lines)} LOC)",
                    "description": f"{rel} has {len(lines)} lines; consider modular splitting.",
                    "severity": "MEDIUM",
                    "loc_or_file": rel,
                })
            if "async def " in text and ("time.sleep(" in text or "requests." in text):
                hotspots.append({
                    "category": "performance_hotspot",
                    "title": "Blocking Call Inside Async Module",
                    "description": f"{rel} combines async def with synchronous time.sleep() or requests.* calls.",
                    "severity": "HIGH",
                    "loc_or_file": rel,
                })
        return hotspots
