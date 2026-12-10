"""Graphify Codebase Intelligence & Knowledge Graph Engine for OpenClone.

Performs incremental AST parsing, module dependency graph construction,
and architectural relationship discovery across project repositories.
Repository: https://github.com/Graphify-Labs/graphify
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


@dataclass
class CodeNode:
    """A node representing a file, module, class, or function in the knowledge graph."""
    id: str
    node_type: str  # "file", "module", "class", "function"
    name: str
    file_path: str
    docstring: Optional[str] = None
    lines: Tuple[int, int] = (1, 1)
    complexity: int = 1
    exports: List[str] = field(default_factory=list)


@dataclass
class CodeEdge:
    """A directed dependency or call relationship between code nodes."""
    source_id: str
    target_id: str
    relation: str  # "imports", "calls", "inherits", "instantiates", "references"
    weight: float = 1.0


class GraphifyCodebaseEngine:
    """Manages the full lifecycle: SCAN -> PARSE -> INDEX -> BUILD GRAPH -> VALIDATE -> STORE -> QUERY -> UPDATE."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.workspace_root = workspace_root or Path.cwd()
        self.nodes: Dict[str, CodeNode] = {}
        self.edges: List[CodeEdge] = []
        self._file_hashes: Dict[str, str] = {}

    def scan_and_index(self, max_files: int = 200) -> Dict[str, Any]:
        """Perform SCAN -> PARSE -> INDEX -> BUILD GRAPH cycle."""
        scanned_count = 0
        parsed_count = 0

        for root, _, files in os.walk(self.workspace_root):
            # Skip virtual environments and hidden directories
            if any(part.startswith(".") or part in ("venv", "node_modules", "dist", "build") for part in Path(root).parts):
                continue
            for file in files:
                if file.endswith(".py"):
                    full_path = Path(root) / file
                    rel_path = str(full_path.relative_to(self.workspace_root)).replace("\\", "/")
                    scanned_count += 1
                    try:
                        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()
                        fhash = hashlib.sha256(content.encode("utf-8")).hexdigest()
                        if self._file_hashes.get(rel_path) == fhash:
                            continue  # Incremental update skip
                        self._file_hashes[rel_path] = fhash
                        self._parse_python_file(rel_path, content)
                        parsed_count += 1
                    except Exception:
                        continue
                    if scanned_count >= max_files:
                        break
            if scanned_count >= max_files:
                break

        return {
            "status": "INDEXED",
            "scanned_files": scanned_count,
            "parsed_files": parsed_count,
            "total_nodes": len(self.nodes),
            "total_edges": len(self.edges),
        }

    def _parse_python_file(self, rel_path: str, content: str) -> None:
        """Parse Python source into AST and extract functions, classes, and imports."""
        file_node_id = f"file:{rel_path}"
        self.nodes[file_node_id] = CodeNode(
            id=file_node_id,
            node_type="file",
            name=Path(rel_path).name,
            file_path=rel_path,
            lines=(1, max(1, len(content.splitlines()))),
        )

        try:
            tree = ast.parse(content)
        except SyntaxError:
            return

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.edges.append(CodeEdge(
                        source_id=file_node_id,
                        target_id=f"module:{alias.name}",
                        relation="imports",
                    ))
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                self.edges.append(CodeEdge(
                    source_id=file_node_id,
                    target_id=f"module:{mod}",
                    relation="imports",
                ))
            elif isinstance(node, ast.ClassDef):
                class_id = f"class:{rel_path}::{node.name}"
                self.nodes[class_id] = CodeNode(
                    id=class_id,
                    node_type="class",
                    name=node.name,
                    file_path=rel_path,
                    docstring=ast.get_docstring(node),
                    lines=(node.lineno, getattr(node, "end_lineno", node.lineno)),
                )
                self.edges.append(CodeEdge(
                    source_id=file_node_id,
                    target_id=class_id,
                    relation="defines",
                ))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                func_id = f"func:{rel_path}::{node.name}"
                self.nodes[func_id] = CodeNode(
                    id=func_id,
                    node_type="function",
                    name=node.name,
                    file_path=rel_path,
                    docstring=ast.get_docstring(node),
                    lines=(node.lineno, getattr(node, "end_lineno", node.lineno)),
                )
                self.edges.append(CodeEdge(
                    source_id=file_node_id,
                    target_id=func_id,
                    relation="defines",
                ))

    def query_relationships(self, target_id_substring: str) -> Dict[str, Any]:
        """Query incoming and outgoing relations for matching nodes."""
        matches = [nid for nid in self.nodes if target_id_substring.lower() in nid.lower()]
        results = {}
        for nid in matches[:10]:
            outgoing = [e.target_id for e in self.edges if e.source_id == nid]
            incoming = [e.source_id for e in self.edges if e.target_id == nid]
            results[nid] = {
                "node": self.nodes[nid],
                "outgoing_relations": outgoing[:10],
                "incoming_relations": incoming[:10],
            }
        return results
