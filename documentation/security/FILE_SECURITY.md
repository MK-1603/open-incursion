# File Security

## Overview

File upload validation and path confinement are implemented in `src/security/file_security.py` (`FileSecurityValidator`).

## Controls

1. **Path Traversal Prevention:** All file paths are resolved with `os.path.realpath` / `Path.resolve()` and verified to remain strictly inside the designated workspace/upload root. Any `..`, null byte (`\x00`), or symlink escape is rejected.
2. **Allowlisted Extensions & Content Types:** Only explicitly permitted file extensions and matching MIME/magic-byte signatures are accepted; executable scripts and binaries are blocked by default.
3. **Size Limits:** Enforces strict maximum byte limits per upload to prevent disk and memory exhaustion.
4. **Safe Filenames:** Normalizes filenames to strip directory components and control characters before storage.
