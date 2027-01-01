"""Optional `.repo-doctor.json` configuration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

CONFIG_NAME = ".repo-doctor.json"
CHECK_NAMES = ("required-files", "readme-sections", "local-links", "secrets", "large-files")
ALLOWED_KEYS = {"ignore", "disable", "max_file_mb"}


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    ignore: tuple[str, ...] = ()
    disable: tuple[str, ...] = ()
    max_file_mb: float | None = None


def _string_list(data: dict, key: str, path: Path) -> tuple[str, ...]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigError(f"{path}: {key} must be a list of strings")
    return tuple(value)


def load_config(path: Path) -> Config:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"cannot read config {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top-level value must be an object")
    unknown_keys = sorted(set(data) - ALLOWED_KEYS)
    if unknown_keys:
        raise ConfigError(f"{path}: unknown key(s): {', '.join(unknown_keys)}")
    ignore = _string_list(data, "ignore", path)
    disable = _string_list(data, "disable", path)
    unknown_checks = [name for name in disable if name not in CHECK_NAMES]
    if unknown_checks:
        raise ConfigError(f"{path}: unknown check name(s): {', '.join(unknown_checks)}")
    max_file_mb = data.get("max_file_mb")
    if max_file_mb is not None:
        if isinstance(max_file_mb, bool) or not isinstance(max_file_mb, (int, float)) or max_file_mb <= 0:
            raise ConfigError(f"{path}: max_file_mb must be a positive number")
        max_file_mb = float(max_file_mb)
    return Config(ignore=ignore, disable=disable, max_file_mb=max_file_mb)


def resolve_config(root: Path, explicit: str | None) -> Config:
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise ConfigError(f"config file not found: {path}")
        return load_config(path)
    candidate = root / CONFIG_NAME
    if candidate.is_file():
        return load_config(candidate)
    return Config()
