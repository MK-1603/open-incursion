"""File Upload & Path Traversal Security (C11).

Validates upload filenames, extensions, MIME types, magic bytes, file sizes,
and ensures safe path containment inside a base directory.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, Iterable, Optional, Set


class FileSecurityError(ValueError):
    """Raised when a file upload or path fails security validation."""


class FileSecurityValidator:
    """Validates uploaded files and resolves paths safely inside base_dir."""

    DEFAULT_ALLOWED_EXTENSIONS: Set[str] = {".txt", ".md", ".json", ".csv", ".png", ".jpg", ".jpeg", ".pdf"}
    MAGIC_SIGNATURES: Dict[str, bytes] = {
        ".png": b"\x89PNG\r\n\x1a\n",
        ".jpg": b"\xff\xd8\xff",
        ".jpeg": b"\xff\xd8\xff",
        ".pdf": b"%PDF-",
    }

    def __init__(
        self,
        allowed_extensions: Optional[Iterable[str]] = None,
        max_bytes: int = 5 * 1024 * 1024,
    ):
        self.allowed_extensions: Set[str] = {
            e.lower() if e.startswith(".") else f".{e.lower()}"
            for e in (allowed_extensions or self.DEFAULT_ALLOWED_EXTENSIONS)
        }
        self.max_bytes = max(1, int(max_bytes))

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Strip directory components and dangerous characters from a filename."""
        if not filename or "\x00" in filename:
            raise FileSecurityError("Invalid filename.")
        base = os.path.basename(filename.replace("\\", "/"))
        if base in {"", ".", ".."}:
            raise FileSecurityError("Path traversal filename rejected.")
        cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
        return cleaned

    def validate_upload(self, filename: str, content: bytes) -> str:
        """Validate filename extension, size, and magic bytes for binary formats."""
        safe_name = self.sanitize_filename(filename)
        ext = Path(safe_name).suffix.lower()
        if ext not in self.allowed_extensions:
            raise FileSecurityError(f"Disallowed file extension: {ext!r}")
        if len(content) > self.max_bytes:
            raise FileSecurityError(f"File size {len(content)} exceeds limit of {self.max_bytes} bytes.")
        expected_magic = self.MAGIC_SIGNATURES.get(ext)
        if expected_magic is not None and not content.startswith(expected_magic):
            raise FileSecurityError(f"File content does not match expected magic bytes for {ext!r}.")
        return safe_name

    @staticmethod
    def resolve_safe_path(base_dir: Path, relative_path: str) -> Path:
        """Resolve `relative_path` inside `base_dir`, blocking traversal outside root."""
        if not relative_path or "\x00" in relative_path:
            raise FileSecurityError("Invalid path.")
        root = base_dir.resolve()
        candidate = (root / relative_path).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise FileSecurityError(f"Path traversal blocked: {relative_path!r} escapes {root}") from exc
        return candidate
