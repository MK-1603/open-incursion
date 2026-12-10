"""Frozen-aware Runtime Path Resolution & User Directory Layout for OpenClone 3.0.1."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Dict


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_bundle_root() -> Path:
    """Return the read-only application bundle root (PyInstaller _MEIPASS or repository root)."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS")).resolve()
    return Path(__file__).resolve().parents[3]


def is_portable_mode() -> bool:
    if os.environ.get("OPENCLONE_PORTABLE", "").strip().lower() in ("1", "true", "yes"):
        return True
    if is_frozen():
        exe_dir = Path(sys.executable).resolve().parent
        if (exe_dir / ".portable").exists():
            return True
    return False


def get_user_config_dir() -> Path:
    """Return mutable user configuration directory (never inside Program Files)."""
    for env_key in ("OPENCLONE_CONFIG_DIR", "OPENCLONE_STATE_DIR", "OPENCLONE_HOME"):
        val = os.environ.get(env_key, "").strip()
        if val:
            return Path(val).expanduser().resolve()
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA", "").strip()
        if appdata:
            return (Path(appdata) / "OpenClone").resolve()
    return (Path.home() / ".openclone").resolve()


def get_user_data_dir() -> Path:
    val = os.environ.get("OPENCLONE_DATA_DIR", "").strip()
    if val:
        return Path(val).expanduser().resolve()
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA", "").strip()
        if local:
            return (Path(local) / "OpenClone").resolve()
    return (Path.home() / ".local" / "share" / "openclone").resolve()


def get_logs_dir() -> Path:
    return get_user_data_dir() / "logs"


def get_cache_dir() -> Path:
    return get_user_data_dir() / "cache"


def describe_runtime_layout() -> Dict[str, str]:
    cfg = get_user_config_dir()
    data = get_user_data_dir()
    return {
        "frozen": str(is_frozen()),
        "portable_mode": str(is_portable_mode()),
        "bundle_root": str(get_bundle_root()),
        "config_dir": str(cfg),
        "data_dir": str(data),
        "auth_dir": str(cfg / "auth"),
        "logs_dir": str(get_logs_dir()),
        "cache_dir": str(get_cache_dir()),
        "projects_dir": str(data / "projects"),
        "sessions_dir": str(data / "sessions"),
    }


def ensure_user_data_layout() -> Dict[str, Path]:
    """Create stable OpenClone user data directories without touching installation binaries."""
    cfg = get_user_config_dir()
    data = get_user_data_dir()
    dirs = {
        "config": cfg / "config",
        "auth": cfg / "auth",
        "logs": get_logs_dir(),
        "cache": get_cache_dir(),
        "projects": data / "projects",
        "sessions": data / "sessions",
    }
    for p in dirs.values():
        p.mkdir(parents=True, exist_ok=True)
    return dirs


def load_config_with_recovery(config_file: Path, defaults: Dict[str, object]) -> Dict[str, object]:
    """Load schema-versioned JSON configuration, recovering safely with a .corrupt backup if malformed."""
    import json
    import shutil

    if not config_file.exists():
        payload = {"schema_version": 1, **defaults}
        config_file.parent.mkdir(parents=True, exist_ok=True)
        config_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return payload

    try:
        parsed = json.loads(config_file.read_text(encoding="utf-8"))
        if isinstance(parsed, dict):
            parsed.setdefault("schema_version", 1)
            return parsed
    except Exception:
        pass

    # Backup corrupted config before restoring defaults
    corrupt_bak = config_file.with_suffix(".corrupt.bak")
    try:
        shutil.copy2(config_file, corrupt_bak)
    except OSError:
        pass
    recovered = {"schema_version": 1, **defaults}
    config_file.write_text(json.dumps(recovered, indent=2), encoding="utf-8")
    return recovered
