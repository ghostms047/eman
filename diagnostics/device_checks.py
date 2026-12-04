"""Presence checks for peripherals. Presence does not prove the device works."""
from __future__ import annotations

import os
from pathlib import Path

from core.config import Config
from diagnostics.result import CheckResult, Status


def _presence(name: str, found: list[str], what: str) -> CheckResult:
    if found:
        return CheckResult(name, Status.OK, f"present: {', '.join(sorted(found)[:4])}")
    return CheckResult(name, Status.UNAVAILABLE, f"no {what} found")


def check_camera(config: Config) -> CheckResult:
    return _presence("camera", [p.name for p in Path("/dev").glob("video*")], "video device")


def check_microphone(config: Config) -> CheckResult:
    return _presence("microphone", [p.name for p in Path("/dev/snd").glob("pcm*c")], "capture device")


def check_speaker(config: Config) -> CheckResult:
    return _presence("speaker", [p.name for p in Path("/dev/snd").glob("pcm*p")], "playback device")


def check_display(config: Config) -> CheckResult:
    found = [os.environ[v] for v in ("WAYLAND_DISPLAY", "DISPLAY") if os.environ.get(v)]
    found += [p.name for p in Path("/dev/dri").glob("card*")]
    return _presence("display", found, "display")


def check_battery(config: Config) -> CheckResult:
    return _presence("battery", [p.name for p in Path("/sys/class/power_supply").glob("BAT*")], "battery")
