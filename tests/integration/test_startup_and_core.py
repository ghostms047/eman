from pathlib import Path

from core.application import EmanApp
from core.config import Config
from core.event_types import Event, EventType
from core.service import Service
from diagnostics.result import Status
from startup.sequence import run_startup_checks

ROOT = Path(__file__).resolve().parents[2]


class Broken(Service):
    name = "broken_tts"

    def start(self):
        raise RuntimeError("no audio")

    def stop(self):
        pass


def test_noncritical_failure_degrades_and_shutdown_works():
    app = EmanApp(Config.load(ROOT))
    app.services.register(Broken())
    app.start()
    app.bus.publish(Event(EventType.SHUTDOWN_REQUESTED, source="touch"))
    assert app._shutdown.wait(2)
    app.stop()
    assert "broken_tts" in app.services.failures


def test_crashing_check_does_not_stop_startup():
    def check_boom(config):
        raise RuntimeError("boom")

    report = run_startup_checks(Config.load(ROOT), stages=(("x", (check_boom,)),))
    assert report.can_boot and report.results[0].status is Status.UNAVAILABLE
