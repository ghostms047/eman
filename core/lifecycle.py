"""Starts services in order and isolates non-critical failures."""
from __future__ import annotations

import logging

from core.event_bus import EventBus
from core.event_types import Event, EventType
from core.service import Service

log = logging.getLogger(__name__)


class CriticalServiceError(RuntimeError):
    pass


class ServiceManager:
    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        self._services: list[Service] = []
        self._running: list[Service] = []
        self.failures: dict[str, str] = {}

    def register(self, service: Service) -> None:
        self._services.append(service)

    def start_all(self) -> None:
        for service in self._services:
            try:
                service.start()
                self._running.append(service)
            except Exception as exc:
                log.exception("Service %s failed to start", service.name)
                self.failures[service.name] = str(exc)
                self._bus.publish(Event(EventType.SERVICE_FAILED,
                                        {"service": service.name, "error": str(exc)}, "service_manager"))
                if service.critical:
                    self.stop_all()
                    raise CriticalServiceError(f"{service.name}: {exc}") from exc

    def stop_all(self) -> None:
        while self._running:
            service = self._running.pop()
            try:
                service.stop()
            except Exception:
                log.exception("Service %s failed to stop", service.name)
