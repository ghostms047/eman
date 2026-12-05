"""Maps (device kind, driver name) to a factory. Add hardware by registering here."""
from __future__ import annotations

from typing import Any, Callable, Mapping

from hardware.device import Device, DeviceError

KINDS = ("display", "screen_touch", "camera", "microphone", "speaker", "side_touch", "light",
         "battery", "sensors")
Factory = Callable[[Mapping[str, Any], dict], Device]  # (device settings, shared objects)


class DeviceRegistry:
    def __init__(self) -> None:
        self._factories: dict[tuple[str, str], Factory] = {}

    def register(self, kind: str, driver: str, factory: Factory) -> None:
        if kind not in KINDS:
            raise ValueError(f"unknown device kind: {kind}")
        if (kind, driver) in self._factories:
            raise ValueError(f"driver already registered: {kind}/{driver}")
        self._factories[kind, driver] = factory

    def drivers(self, kind: str) -> list[str]:
        return sorted(d for k, d in self._factories if k == kind)

    def create(self, kind: str, settings: Mapping[str, Any], shared: dict) -> Device:
        driver = settings.get("driver", "none")
        factory = self._factories.get((kind, driver))
        if factory is None:
            raise DeviceError(f"no '{driver}' driver for {kind}; available: {self.drivers(kind)}")
        return factory(settings, shared)
