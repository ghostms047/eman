"""Interfaces every device driver implements."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class DeviceError(RuntimeError):
    pass


class DeviceStatus(Enum):
    OK = "ok"
    STUB = "stub"              # development stand-in; no real hardware behind it
    UNAVAILABLE = "unavailable"


class Device(ABC):
    kind: str = "device"
    is_stub: bool = False

    def open(self) -> None:
        """Acquire the hardware. Raise DeviceError if it is not usable."""

    def close(self) -> None:
        """Release the hardware and leave outputs off. Safe to call twice."""


@dataclass(frozen=True)
class BatteryReading:
    percent: float
    charging: bool | None = None


@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    rgb: bytes


class Battery(Device):
    kind = "battery"

    @abstractmethod
    def read(self) -> BatteryReading | None:
        """None means no measurement yet; never invent one."""


class SideTouch(Device):
    """The touch sensor at the side light; holding it turns Eman off."""
    kind = "side_touch"

    @abstractmethod
    def is_touched(self) -> bool | None:
        """None means the state is not known yet."""


@dataclass(frozen=True)
class TouchPoint:
    x: float  # 0..1 from the left edge of the screen
    y: float  # 0..1 from the top edge


class ScreenTouch(Device):
    """The touch layer of the active screen surface. One finger for now."""
    kind = "screen_touch"

    @abstractmethod
    def read(self) -> TouchPoint | None:
        """None means nothing is touching. Raise DeviceError on a fault."""


class Light(Device):
    """The indicator on the right side of the body."""
    kind = "light"

    @abstractmethod
    def show(self, red: int, green: int, blue: int, blink: bool = False) -> None: ...


class Sensors(Device):
    kind = "sensors"

    @abstractmethod
    def read(self) -> dict[str, float]: ...


class Camera(Device):
    kind = "camera"

    @abstractmethod
    def capture(self) -> Frame: ...


class Microphone(Device):
    """Audio is signed 16-bit little-endian PCM."""
    kind = "microphone"

    @abstractmethod
    def record(self, seconds: float) -> bytes: ...


class Speaker(Device):
    kind = "speaker"

    @abstractmethod
    def play(self, pcm: bytes) -> None: ...

    @abstractmethod
    def silence(self) -> None:
        """Stop any sound immediately."""


class Display(Device):
    kind = "display"

    @abstractmethod
    def set_power(self, on: bool) -> None: ...

    @abstractmethod
    def set_brightness(self, level: float) -> None: ...
