"""Which side of the dual-sided touch panel Eman drives.

A surface is one side: its display plus its touch layer. Exactly one surface is
active; others are never opened. Driving both sides later means returning several
surfaces here and keying devices by surface in HardwareManager.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from core.config import Config, ConfigError

SCREEN_KINDS = {"display": "display", "screen_touch": "touch"}  # device kind -> surface key


@dataclass(frozen=True)
class Surface:
    name: str
    width: int
    height: int
    devices: Mapping[str, Mapping[str, Any]]  # device kind -> driver settings


def active_surface(config: Config) -> Surface:
    name = config.get("hardware.screen.active_surface")
    if not isinstance(name, str):
        raise ConfigError("hardware.screen.active_surface must name one surface")
    entry = config.get(f"hardware.screen.surfaces.{name}")
    if not isinstance(entry, dict):
        raise ConfigError(f"active screen surface is not defined: {name}")
    size = entry.get("resolution")
    if not (isinstance(size, list) and len(size) == 2
            and all(isinstance(v, int) and v > 0 for v in size)):
        raise ConfigError(f"surface {name}: resolution must be [width, height]")
    devices = {kind: entry[key] for kind, key in SCREEN_KINDS.items() if key in entry}
    return Surface(name, size[0], size[1], devices)
