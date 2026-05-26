from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values

from .errors import WindMcpError


@dataclass(frozen=True, slots=True)
class ApiKeyInfo:
    key: str = field(repr=False)
    source: str
    path: Path | None = None


def project_root_from_package() -> Path:
    return Path.cwd()


def default_global_config() -> Path:
    return Path.home() / ".wind-aifinmarket" / "config"


def mask_key(key: str | None) -> str:
    if not key or len(key) <= 8:
        return "***"
    return f"{key[:4]}***{key[-4:]}"


def _read_dotenv_key(path: Path) -> str | None:
    if not path.exists():
        return None
    values = dotenv_values(path)
    value = values.get("WIND_API_KEY")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def resolve_api_key(project_root: str | Path | None = None, global_config: str | Path | None = None) -> ApiKeyInfo:
    env_key = os.getenv("WIND_API_KEY")
    if env_key:
        return ApiKeyInfo(key=env_key, source="environment")

    root = Path(project_root) if project_root is not None else project_root_from_package()
    project_env = root / ".env"
    project_key = _read_dotenv_key(project_env)
    if project_key:
        return ApiKeyInfo(key=project_key, source="project_env", path=project_env)

    global_path = Path(global_config) if global_config is not None else default_global_config()
    global_key = _read_dotenv_key(global_path)
    if global_key:
        return ApiKeyInfo(key=global_key, source="global_config", path=global_path)

    raise WindMcpError(
        "KEY_MISSING",
        "WIND_API_KEY was not found in the environment, project .env, or ~/.wind-aifinmarket/config",
    )
