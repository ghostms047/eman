"""Eman entry point."""
from __future__ import annotations

import argparse
import logging
import signal
import sys
from pathlib import Path

from core.application import EmanApp
from core.config import Config, ConfigError
from core.event_types import Event, EventType
from core.logger import setup_logging
from core.persistence import StatePersistence
from hardware.hardware_manager import HardwareManager
from hardware.power import power_off
from offline.network_guard import NetworkGuard
from offline.offline_checker import report as offline_report
from startup.sequence import run_startup_checks

ROOT = Path(__file__).resolve().parent
log = logging.getLogger("eman")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Eman offline desktop robot")
    parser.add_argument("--check", action="store_true", help="run self-check and exit")
    args = parser.parse_args(argv)
    try:
        config = Config.load(ROOT)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    setup_logging(config)
    app = EmanApp(config)
    guard = None
    if config.get("system.network_guard.enabled", True):
        guard = NetworkGuard(
            config.get("system.network_guard.allow_loopback", True),
            lambda v: app.bus.publish(Event(EventType.NETWORK_VIOLATION,
                                            {"target": v.target, "caller": v.caller}, "offline")))
        guard.install()
    try:
        startup = run_startup_checks(config)
        print(startup.format())
        problems = offline_report(ROOT, guard)
        for problem in problems:
            log.error("Offline check: %s", problem)
        if args.check:
            return 0 if startup.can_boot and not problems else 1
        if not startup.can_boot:
            log.critical("A critical check failed; not booting")
            return 1
        signal.signal(signal.SIGINT, lambda *_: app.request_shutdown())
        signal.signal(signal.SIGTERM, lambda *_: app.request_shutdown())
        app.services.register(HardwareManager(config, app.bus, app.state))
        app.services.register(StatePersistence(
            app.state, config.path("system.data_dir") / "state.json"))
        app.start()
        log.info("Eman core ready%s. Press Ctrl+C to stop.", " (degraded)" if startup.degraded else "")
        try:
            app.wait()
        finally:
            app.stop()
        power_off(config.get("hardware.power_off_command"), app.shutdown_reason)
        return 0
    finally:
        if guard:
            guard.uninstall()


if __name__ == "__main__":
    raise SystemExit(main())
