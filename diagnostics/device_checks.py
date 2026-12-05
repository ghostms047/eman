"""Presence checks for peripherals. Presence does not prove the device works."""
from __future__ import annotations

import os
from pathlib import Path

from core.config import Config
from diagnostics.result import CheckResult, Status


def _presence(config: Config, name: str, found: list[str], what: str,
              section: str | None = None) -> CheckResult:
    section = section or f"hardware.{name}"
    driver = config.get(f"{section}.driver", "none")
    if driver == "mock":
        seen = f"{what} present" if found else f"no {what} found"
        return CheckResult(name, Status.DEGRADED if found else Status.UNAVAILABLE,
                           f"{seen}; using development stub")
    if driver == "serial":
        port = config.get(f"{section}.port", "/dev/ttyACM0")
        exists = Path(port).exists()
        return CheckResult(name, Status.OK if exists else Status.UNAVAILABLE,
                           f"serial port {port} {'present' if exists else 'missing'}")
    if found:
        return CheckResult(name, Status.OK,
                           f"present: {', '.join(sorted(found)[:4])}; driver {driver}")
    return CheckResult(name, Status.UNAVAILABLE, f"no {what} found; driver {driver}")


def check_camera(config: Config) -> CheckResult:
    return _presence(config, "camera", [p.name for p in Path("/dev").glob("video*")], "video device")


def check_microphone(config: Config) -> CheckResult:
    return _presence(config, "microphone", [p.name for p in Path("/dev/snd").glob("pcm*c")], "capture device")


def check_speaker(config: Config) -> CheckResult:
    return _presence(config, "speaker", [p.name for p in Path("/dev/snd").glob("pcm*p")], "playback device")


def check_display(config: Config) -> CheckResult:
    found = [os.environ[v] for v in ("WAYLAND_DISPLAY", "DISPLAY") if os.environ.get(v)]
    found += [p.name for p in Path("/dev/dri").glob("card*")]
    surface = config.get("hardware.screen.active_surface")
    return _presence(config, "display", found, "display",
                     f"hardware.screen.surfaces.{surface}.display")


def check_battery(config: Config) -> CheckResult:
    return _presence(config, "battery", [p.name for p in Path("/sys/class/power_supply").glob("BAT*")], "battery")
