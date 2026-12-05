"""Owns all devices: opens them, polls inputs, publishes events, switches outputs off.

Only this layer talks to drivers. Other subsystems see events and state.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable

from core.config import Config, ConfigError
from core.event_bus import EventBus
from core.event_types import Event, EventType
from core.service import Service
from core.state import StateStore
from hardware.device import BatteryReading, Device, DeviceError, DeviceStatus, TouchPoint
from hardware.device_registry import KINDS, DeviceRegistry
from hardware.drivers import default_registry
from hardware.indicator import light_for
from hardware.screen import SCREEN_KINDS, Surface, active_surface
from hardware.touch_hold import HoldDetector

log = logging.getLogger(__name__)


class HardwareManager(Service):
    name = "hardware"

    def __init__(self, config: Config, bus: EventBus, state: StateStore,
                 registry: DeviceRegistry | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.config, self.bus, self.state, self.clock = config, bus, state, clock
        self.registry = registry or default_registry()
        self.devices: dict[str, Device] = {}      # only devices that are currently usable
        self.status: dict[str, DeviceStatus] = {}
        self.errors: dict[str, str] = {}
        self._configured: dict[str, Device] = {}
        self._shared: dict = {}
        self.hold = HoldDetector(config.get("hardware.side_touch.shutdown_hold_s", 5.0),
                                 config.get("hardware.side_touch.release_debounce_s", 0.15))
        self._poll_s = config.get("hardware.poll_ms", 50) / 1000
        self._battery_s = config.get("hardware.battery.poll_s", 5.0)
        self._retry_s = config.get("hardware.retry_s", 10.0)
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._touched = False
        self.surface: Surface | None = None       # the one screen side in use
        self._screen_point: TouchPoint | None = None
        self._battery: BatteryReading | None = None
        self._next_battery = 0.0
        self._next_retry = 0.0
        self._look = None
        self._light_due = 0.0

    # lifecycle
    def start(self, threaded: bool = True) -> None:
        try:
            self.surface = active_surface(self.config)
        except ConfigError as exc:
            log.error("Screen configuration: %s", exc)
            for kind in SCREEN_KINDS:
                self._failed(kind, exc)
        for kind in KINDS:
            if kind in SCREEN_KINDS:
                settings = self.surface.devices.get(kind) if self.surface else None
            else:
                settings = self.config.get(f"hardware.{kind}")
            if not settings or settings.get("driver", "none") == "none":
                continue
            try:
                self._configured[kind] = self.registry.create(kind, settings, self._shared)
            except Exception as exc:
                self._failed(kind, exc)
                continue
            self._open(kind)
        self._next_retry = self.clock() + self._retry_s
        self._update_light()
        if threaded:
            self._stop.clear()
            self._thread = threading.Thread(target=self._run, name="hardware", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(5)
            if self._thread.is_alive():
                log.error("Hardware thread did not stop")
            self._thread = None
        speaker = self.devices.get("speaker")
        if speaker:
            self._safely("speaker", speaker.silence)
        for kind, device in reversed(list(self._configured.items())):
            self._safely(kind, device.close)
        self.devices.clear()

    def _safely(self, kind: str, action: Callable[[], None]) -> None:
        try:
            action()
        except Exception:
            log.exception("Could not shut down %s cleanly", kind)

    def _run(self) -> None:
        while not self._stop.wait(self._poll_s):
            try:
                self.poll()
            except Exception:
                log.exception("Hardware poll failed")

    # device bookkeeping
    def _open(self, kind: str) -> None:
        device = self._configured[kind]
        try:
            device.open()
        except Exception as exc:
            self._safely(kind, device.close)
            self._failed(kind, exc)
            return
        self.devices[kind] = device
        self.errors.pop(kind, None)
        self._set_status(kind, DeviceStatus.STUB if device.is_stub else DeviceStatus.OK)
        if kind == "light":
            self._look = None  # a reconnected light needs its colour again

    def _failed(self, kind: str, error: Exception) -> None:
        device = self.devices.pop(kind, None)
        if device:
            self._safely(kind, device.close)
        self.errors[kind] = str(error)
        if kind == "side_touch":
            self.hold.reset()  # a faulty sensor must never complete a hold
            self._set_touched(False)
        if kind == "screen_touch":
            self._set_screen_point(None, cancelled=True)  # not a tap
        if kind == "battery":
            self._set_battery(None)
        self._set_status(kind, DeviceStatus.UNAVAILABLE)

    def _set_status(self, kind: str, status: DeviceStatus) -> None:
        if self.status.get(kind) is status:
            return
        self.status[kind] = status
        detail = self.errors.get(kind, "")
        log.info("Device %s: %s %s", kind, status.value, detail)
        self.bus.publish(Event(EventType.DEVICE_STATUS_CHANGED,
                               {"device": kind, "status": status.value, "detail": detail},
                               self.name))

    def _use(self, kind: str, action: Callable[[Device], object]):
        device = self.devices.get(kind)
        if device is None:
            return None
        try:
            return action(device)
        except DeviceError as exc:
            self._failed(kind, exc)
            return None

    # polling
    def poll(self) -> None:
        now = self.clock()
        if now >= self._next_retry:
            self._next_retry = now + self._retry_s
            for kind in [k for k in self._configured if k not in self.devices]:
                self._open(kind)
        if now >= self._next_battery and "battery" in self.devices:
            self._next_battery = now + self._battery_s
            reading = self._use("battery", lambda d: d.read())
            if "battery" in self.devices:
                self._set_battery(reading)
        if "screen_touch" in self.devices:
            point = self._use("screen_touch", lambda d: d.read())
            if "screen_touch" in self.devices:
                self._set_screen_point(point)
        touched = self._use("side_touch", lambda d: d.is_touched())
        if touched is not None:
            self._set_touched(touched)
            if self.hold.update(touched, now):
                log.warning("Touch held %.1f s: shutting down", self.hold.hold_s)
                self.bus.publish(Event(EventType.SHUTDOWN_REQUESTED,
                                       {"reason": "touch_hold"}, "touch"))
        self._update_light()

    def _set_touched(self, touched: bool) -> None:
        if touched != self._touched:
            self._touched = touched
            kind = EventType.TOUCH_STARTED if touched else EventType.TOUCH_ENDED
            self.bus.publish(Event(kind, source=self.name))

    def _set_screen_point(self, point: TouchPoint | None, cancelled: bool = False) -> None:
        previous = self._screen_point
        if point:
            point = TouchPoint(min(max(point.x, 0.0), 1.0), min(max(point.y, 0.0), 1.0))
        if point == previous:
            return
        self._screen_point = point
        if previous is None:
            kind = EventType.SCREEN_TOUCH_STARTED
        elif point is None:
            kind = EventType.SCREEN_TOUCH_ENDED
        else:
            kind = EventType.SCREEN_TOUCH_MOVED
        at = point or previous
        payload = {"surface": self.surface.name, "x": at.x, "y": at.y}
        if kind is EventType.SCREEN_TOUCH_ENDED:
            payload["cancelled"] = cancelled
        self.bus.publish(Event(kind, payload, self.name))

    def _set_battery(self, reading: BatteryReading | None) -> None:
        if reading == self._battery:
            return
        self._battery = reading
        percent = reading.percent if reading else None
        charging = reading.charging if reading else None
        self.state.update(self.name, battery_percent=percent, battery_charging=charging)
        self.bus.publish(Event(EventType.BATTERY_CHANGED,
                               {"percent": percent, "charging": charging}, self.name))

    def _update_light(self) -> None:
        look = light_for(self._battery, self.hold.holding, self.config.get("hardware.light"))
        now = self.clock()
        # Repeated now and then: a reset board forgets its colour, and writing finds faults.
        if "light" in self.devices and (look != self._look or now >= self._light_due):
            self._look, self._light_due = look, now + 2.0
            self._use("light", lambda d: d.show(*look))
