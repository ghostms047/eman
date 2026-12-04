"""Host checks using only the standard library (Linux-first)."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from core.config import Config
from diagnostics.result import CheckResult, Status


def check_cpu(config: Config) -> CheckResult:
    return CheckResult("cpu", Status.OK, f"{os.cpu_count()} logical cores")


def check_ram(config: Config) -> CheckResult:
    try:
        gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3
    except (AttributeError, ValueError, OSError) as exc:
        return CheckResult("ram", Status.UNAVAILABLE, f"cannot read: {exc}")
    need = config.get("system.diagnostics.min_ram_gb", 16)
    # Firmware and kernel reserve some memory, so allow a 10% margin.
    status = Status.OK if gb >= need * 0.9 else Status.DEGRADED
    return CheckResult("ram", status, f"{gb:.1f} GB (recommended {need})")


def check_storage(config: Config) -> CheckResult:
    free = shutil.disk_usage(config.root).free / 1024**3
    need = config.get("system.diagnostics.min_free_disk_gb", 20)
    return CheckResult("storage", Status.OK if free >= need else Status.DEGRADED, f"{free:.1f} GB free")


def check_gpu(config: Config) -> CheckResult:
    tool = shutil.which("nvidia-smi")
    if not tool:
        return CheckResult("gpu", Status.UNAVAILABLE, "nvidia-smi not found")
    try:
        out = subprocess.run([tool, "--query-gpu=name,memory.total", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=10, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return CheckResult("gpu", Status.UNAVAILABLE, f"nvidia-smi failed: {exc}")
    return CheckResult("gpu", Status.OK, out)


def check_temperature(config: Config) -> CheckResult:
    readings = []
    for zone in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
        try:
            readings.append(int(zone.read_text()) / 1000)
        except (OSError, ValueError):
            continue
    if not readings:
        return CheckResult("temperature", Status.UNAVAILABLE, "no readable sensors")
    limit = config.get("system.diagnostics.max_temperature_c", 85)
    peak = max(readings)
    return CheckResult("temperature", Status.OK if peak < limit else Status.DEGRADED, f"peak {peak:.0f} C")
