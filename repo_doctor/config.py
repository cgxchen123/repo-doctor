"""Optional `.repo-doctor.json` or `pyproject.toml` configuration."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .checks import CHECK_DESCRIPTIONS

CONFIG_NAME = ".repo-doctor.json"
PYPROJECT_NAME = "pyproject.toml"
PYPROJECT_TABLE = "repo-doctor"
CHECK_NAMES = tuple(CHECK_DESCRIPTIONS)
FAIL_ON_VALUES = ("error", "warning", "info")
ALLOWED_KEYS = {"ignore", "disable", "max_file_mb", "fail_on", "baseline"}
DEFAULT_CONFIG_TEXT = (
    "{\n"
    '  "ignore": [],\n'
    '  "disable": [],\n'
    '  "max_file_mb": 1.0,\n'
    '  "fail_on": "error"\n'
    "}\n"
)


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    ignore: tuple[str, ...] = ()
    disable: tuple[str, ...] = ()
    max_file_mb: float | None = None
    fail_on: str | None = None
    baseline: str | None = None


def _string_list(data: dict, key: str, path: Path) -> tuple[str, ...]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ConfigError(f"{path}: {key} must be a list of strings")
    return tuple(value)


def _validate(data: dict, path: Path) -> Config:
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
    fail_on = data.get("fail_on")
    if fail_on is not None and fail_on not in FAIL_ON_VALUES:
        raise ConfigError(f"{path}: fail_on must be one of: error, warning, info")
    baseline = data.get("baseline")
    if baseline is not None and (not isinstance(baseline, str) or not baseline.strip()):
        raise ConfigError(f"{path}: baseline must be a non-empty string")
    return Config(ignore=ignore, disable=disable, max_file_mb=max_file_mb, fail_on=fail_on, baseline=baseline)


def load_config(path: Path) -> Config:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"cannot read config {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top-level value must be an object")
    return _validate(data, path)


def load_pyproject_config(path: Path) -> Config | None:
    try:
        import tomllib
    except ModuleNotFoundError:
        return None
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"cannot read config {path}: {exc}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"invalid TOML in {path}: {exc}") from exc
    tool = data.get("tool")
    table = tool.get(PYPROJECT_TABLE) if isinstance(tool, dict) else None
    if table is None:
        return None
    if not isinstance(table, dict):
        raise ConfigError(f"{path}: [tool.{PYPROJECT_TABLE}] must be a table")
    return _validate(table, path)


def resolve_config(root: Path, explicit: str | None) -> Config:
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise ConfigError(f"config file not found: {path}")
        return load_config(path)
    candidate = root / CONFIG_NAME
    if candidate.is_file():
        return load_config(candidate)
    pyproject = root / PYPROJECT_NAME
    if pyproject.is_file():
        config = load_pyproject_config(pyproject)
        if config is not None:
            return config
    return Config()
