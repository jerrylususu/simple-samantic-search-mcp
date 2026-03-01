from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

ENV_PREFIX = "OSMCP_"


class Settings(BaseModel):
    obsidian_root: Path | None = None
    db_path: Path = Path(".lancedb")

    chunk_table: str = "note_chunks"
    file_table: str = "indexed_files"

    embedding_base_url: str = "http://127.0.0.1:11434/v1"
    embedding_api_key: str = "ollama"
    embedding_model: str = "bge-m3"
    embedding_timeout_seconds: float = 60.0
    embedding_batch_size: int = 32

    default_top_k: int = 8
    max_chunk_chars: int = 1200
    chunk_overlap_chars: int = 160

    include_globs: list[str] = Field(default_factory=lambda: ["**/*.md"])
    exclude_globs: list[str] = Field(
        default_factory=lambda: [
            ".obsidian/**",
            "**/.obsidian/**",
            "**/.trash/**",
            "**/node_modules/**",
            "**/.git/**",
        ]
    )

    mcp_name: str = "obsidian-semantic-mcp"
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8000
    mcp_streamable_http_path: str = "/mcp"


def _flatten_config(config_data: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in config_data.items():
        if isinstance(value, dict):
            for sub_key, sub_value in value.items():
                flat[f"{key}_{sub_key}"] = sub_value
        else:
            flat[key] = value
    return flat


def _parse_env_override(raw: str, current_value: Any) -> Any:
    if isinstance(current_value, bool):
        return raw.lower() in {"1", "true", "yes", "on"}
    if isinstance(current_value, int):
        return int(raw)
    if isinstance(current_value, float):
        return float(raw)
    if isinstance(current_value, Path):
        return Path(raw)
    if isinstance(current_value, list):
        return [item.strip() for item in raw.split(",") if item.strip()]
    if current_value is None:
        # Best effort for None defaults. Keep string unless it looks like a list.
        if "," in raw:
            return [item.strip() for item in raw.split(",") if item.strip()]
        return raw
    return raw


def resolve_config_path(config_path: str | Path | None) -> Path | None:
    if config_path:
        return Path(config_path).expanduser().resolve()
    env_config = os.getenv(f"{ENV_PREFIX}CONFIG")
    if env_config:
        return Path(env_config).expanduser().resolve()
    default = Path("config.toml").resolve()
    if default.exists():
        return default
    return None


def load_settings(config_path: str | Path | None = None) -> Settings:
    data: dict[str, Any] = {}
    resolved_config = resolve_config_path(config_path)

    if resolved_config and resolved_config.exists():
        with resolved_config.open("rb") as f:
            raw = tomllib.load(f)
        data.update(_flatten_config(raw))

    baseline = Settings(**data)

    for field_name in Settings.model_fields:
        env_name = f"{ENV_PREFIX}{field_name.upper()}"
        raw = os.getenv(env_name)
        if raw is None:
            continue
        current = getattr(baseline, field_name)
        data[field_name] = _parse_env_override(raw, current)

    try:
        settings = Settings(**data)
    except ValidationError as exc:
        raise ValueError(f"Invalid configuration: {exc}") from exc

    # Resolve relative paths against config file dir if possible; otherwise cwd.
    path_base = resolved_config.parent if resolved_config else Path.cwd()

    if settings.db_path and not settings.db_path.is_absolute():
        settings.db_path = (path_base / settings.db_path).resolve()

    if settings.obsidian_root and not settings.obsidian_root.is_absolute():
        settings.obsidian_root = (path_base / settings.obsidian_root).resolve()

    return settings
