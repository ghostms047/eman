"""JSON configuration loading. `<name>.local.json` overrides `<name>.json`."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SECTIONS = ("system", "ai", "voice", "face", "emotion", "memory",
            "hardware", "safety", "personality", "performance")


class ConfigError(Exception):
    pass


def _merge(base: dict, override: dict) -> dict:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ConfigError(f"Cannot load {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path} must contain a JSON object")
    return data


class Config:
    def __init__(self, sections: dict[str, dict], root: Path) -> None:
        self._sections = sections
        self.root = root

    @classmethod
    def load(cls, root: Path) -> "Config":
        sections = {}
        for name in SECTIONS:
            data = _read(root / "config" / f"{name}.json")
            local = root / "config" / f"{name}.local.json"
            if local.exists():
                data = _merge(data, _read(local))
            sections[name] = data
        return cls(sections, root)

    def get(self, dotted: str, default: Any = None) -> Any:
        node: Any = self._sections
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def path(self, dotted: str) -> Path:
        value = self.get(dotted)
        if not isinstance(value, str):
            raise ConfigError(f"Missing path setting: {dotted}")
        return self.root / value
