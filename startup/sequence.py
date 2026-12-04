"""Ordered startup self-check. Only critical failures stop the boot."""
from __future__ import annotations

import logging
from dataclasses import dataclass

from core.config import Config
from diagnostics import device_checks as dev
from diagnostics import software_checks as sw
from diagnostics import system_checks as sysc
from diagnostics.result import CheckResult, Status
from diagnostics.runner import Check, run_check

log = logging.getLogger(__name__)

STAGES: tuple[tuple[str, tuple[Check, ...]], ...] = (
    ("hardware", (sysc.check_cpu, sysc.check_ram, sysc.check_gpu, sysc.check_temperature,
                  dev.check_display, dev.check_battery)),
    ("storage", (sysc.check_storage,)),
    ("database", (sw.check_database,)),
    ("model", (sw.check_ai_model,)),
    ("voice", (dev.check_microphone, dev.check_speaker, sw.check_stt, sw.check_tts)),
    ("camera", (dev.check_camera,)),
    ("face_engine", (sw.check_face_renderer,)),
)
CRITICAL_CHECKS = frozenset({sw.check_database})


@dataclass(frozen=True)
class StartupReport:
    results: tuple[CheckResult, ...]

    @property
    def can_boot(self) -> bool:
        return not any(r.critical and r.status is Status.UNAVAILABLE for r in self.results)

    @property
    def degraded(self) -> bool:
        return any(r.status is not Status.OK for r in self.results)

    def format(self) -> str:
        return "\n".join(f"{r.name:<14} {r.status.value:<16} {r.detail}" for r in self.results)


def run_startup_checks(config: Config, stages=STAGES) -> StartupReport:
    results: list[CheckResult] = []
    for stage, checks in stages:
        log.info("Startup stage: %s", stage)
        results += [run_check(c, config, c in CRITICAL_CHECKS) for c in checks]
    return StartupReport(tuple(results))
