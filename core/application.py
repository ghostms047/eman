"""Eman Core: wires the bus, state and services, and owns safe shutdown."""
from __future__ import annotations

import logging
import threading

from core.config import Config
from core.event_bus import EventBus
from core.event_types import Event, EventType
from core.lifecycle import ServiceManager
from core.state import StateStore

log = logging.getLogger(__name__)


class EmanApp:
    def __init__(self, config: Config) -> None:
        self.config = config
        self.bus = EventBus()
        self.state = StateStore(self.bus)
        self.services = ServiceManager(self.bus)
        self._shutdown = threading.Event()
        self.shutdown_reason: str | None = None
        self.bus.subscribe(EventType.SHUTDOWN_REQUESTED, self._on_shutdown)

    def start(self) -> None:
        self.bus.start()
        try:
            self.services.start_all()
        except Exception:
            self.bus.stop()
            raise
        self.bus.publish(Event(EventType.SYSTEM_READY, source="core"))

    def wait(self) -> None:
        # Short waits keep the main thread responsive to signals.
        while not self._shutdown.wait(0.5):
            pass

    def request_shutdown(self) -> None:
        self._shutdown.set()

    def stop(self) -> None:
        self.services.stop_all()
        self.bus.stop()
        log.info("Eman stopped cleanly")

    def _on_shutdown(self, event: Event) -> None:
        log.info("Shutdown requested by %s", event.source)
        self.shutdown_reason = event.payload.get("reason")
        self.request_shutdown()
