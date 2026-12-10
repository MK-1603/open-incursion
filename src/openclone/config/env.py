"""Centralized Configuration System for OpenClone.

Provides structured access to environment variables, .env loading,
deployment profiles, and runtime security validation without exposing secrets.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.openclone.core.runtime_paths import (
    describe_runtime_layout,
    get_user_config_dir,
    get_user_data_dir,
)


SUPPORTED_ENV_VARS: Dict[str, str] = {
    "OPENCLONE_ENV": "application",
    "OPENCLONE_HOME": "application",
    "OPENCLONE_WORKSPACE_ROOT": "application",
    "OPENCLONE_LOG_LEVEL": "application",
    "OPENCLONE_DATA_DIR": "application",
    "OPENCLONE_CONFIG_DIR": "application",
    "OPENCLONE_STATE_DIR": "application",
    "OPENCLONE_PORTABLE": "application",
    "NO_COLOR": "application",
    "OPENAI_API_KEY": "ai-provider",
    "ANTHROPIC_API_KEY": "ai-provider",
    "GEMINI_API_KEY": "ai-provider",
    "GOOGLE_API_KEY": "ai-provider",
    "KIMI_API_KEY": "ai-provider",
    "DASHSCOPE_API_KEY": "ai-provider",
    "OPENCLONE_CHATGPT_CLIENT_ID": "ai-oauth",
    "OPENCLONE_CHATGPT_HOST_ID": "ai-oauth",
    "OPENCLONE_DEFAULT_PROVIDER": "application",
    "OPENCLONE_DEFAULT_MODEL": "application",
    "DATABASE_URL": "database",
    "REDIS_URL": "cache",
    "CLOUDINARY_CLOUD_NAME": "storage",
    "CLOUDINARY_API_KEY": "storage",
    "CLOUDINARY_API_SECRET": "storage",
    "GITHUB_TOKEN": "vcs",
    "GH_TOKEN": "vcs",
    "VERCEL_TOKEN": "deployment",
    "RENDER_API_KEY": "deployment",
    "RESEND_API_KEY": "email",
}


def load_dotenv_file(env_path: Path, *, override: bool = False) -> Dict[str, str]:
    """Safely parse a .env file into os.environ without executing shell code."""
    loaded: Dict[str, str] = {}
    if not env_path.is_file():
        return loaded
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if not key:
            continue
        if override or key not in os.environ:
            os.environ[key] = val
            loaded[key] = "[SET]"
    return loaded


@dataclass
class EnvironmentConfig:
    """Canonical environment configuration with safe defaults."""

    env_name: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    workspace_root: Path = field(default_factory=Path.cwd)
    config_dir: Path = field(default_factory=get_user_config_dir)
    data_dir: Path = field(default_factory=get_user_data_dir)
    allow_unapproved_tools: bool = False
    rate_limit_enabled: bool = True
    audit_ledger_enabled: bool = True

    @classmethod
    def from_env(cls, env: Optional[Dict[str, str]] = None) -> "EnvironmentConfig":
        """Instantiate configuration from environment variables."""
        source = env if env is not None else os.environ
        env_name = source.get("OPENCLONE_ENV", source.get("ENVIRONMENT", "development")).lower()
        debug = source.get("OPENCLONE_DEBUG", "").lower() in ("1", "true", "yes")
        log_level = source.get("OPENCLONE_LOG_LEVEL", "INFO").upper()

        root_str = source.get("OPENCLONE_WORKSPACE_ROOT") or source.get("OPENCLONE_WORKSPACE")
        workspace_root = Path(root_str).resolve() if root_str else Path.cwd()

        return cls(
            env_name=env_name,
            debug=debug,
            log_level=log_level,
            workspace_root=workspace_root,
            config_dir=get_user_config_dir(),
            data_dir=get_user_data_dir(),
            allow_unapproved_tools=source.get("OPENCLONE_ALLOW_UNAPPROVED", "").lower() == "true",
            rate_limit_enabled=source.get("OPENCLONE_RATE_LIMIT", "true").lower() != "false",
            audit_ledger_enabled=source.get("OPENCLONE_LEDGER", "true").lower() != "false",
        )


def validate_environment(env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Validate environment configuration and report configured/missing optional variables without exposing secrets."""
    source = env if env is not None else os.environ
    configured: List[str] = []
    missing_optional: List[str] = []
    for var_name in SUPPORTED_ENV_VARS:
        if source.get(var_name, "").strip():
            configured.append(var_name)
        else:
            missing_optional.append(var_name)
    return {
        "ok": True,
        "layout": describe_runtime_layout(),
        "configured_vars": configured,
        "missing_optional_vars": missing_optional,
    }
