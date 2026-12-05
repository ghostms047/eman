"""Chooses the side light's colour from battery and touch state."""
from __future__ import annotations

from typing import Mapping

from hardware.device import BatteryReading

DEFAULTS = {
    "low_percent": 20, "critical_percent": 10,
    "colours": {"normal": [0, 255, 145], "charging": [40, 120, 255], "low": [255, 150, 0],
                "critical": [255, 0, 0], "holding": [255, 255, 255], "unknown": [40, 40, 40]},
}
Look = tuple[int, int, int, bool]


def light_for(battery: BatteryReading | None, holding: bool,
              settings: Mapping | None = None) -> Look:
    merged = {**DEFAULTS, **(settings or {})}
    colours = {**DEFAULTS["colours"], **merged["colours"]}
    blink = False
    if holding:
        name, blink = "holding", True
    elif battery is None:
        name = "unknown"
    elif battery.charging:
        name = "charging"
    elif battery.percent <= merged["critical_percent"]:
        name, blink = "critical", True
    elif battery.percent <= merged["low_percent"]:
        name = "low"
    else:
        name = "normal"
    r, g, b = colours[name]
    return r, g, b, blink
