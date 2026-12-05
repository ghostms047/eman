"""DEVELOPMENT STUBS. They talk to no hardware and report status "stub".

Tests and the simulator set their fields to imitate input. Untouched, they report
no battery reading, no touch and no sensor values, and refuse to capture.
"""
from __future__ import annotations

from collections import deque

from hardware.device import (Battery, BatteryReading, Camera, DeviceError, Display, Frame,
                             Light, Microphone, ScreenTouch, Sensors, SideTouch, Speaker,
                             TouchPoint)


class StubBattery(Battery):
    is_stub = True
    reading: BatteryReading | None = None

    def read(self) -> BatteryReading | None:
        return self.reading


class StubSideTouch(SideTouch):
    is_stub = True
    touched = False

    def is_touched(self) -> bool:
        return self.touched


class StubScreenTouch(ScreenTouch):
    is_stub = True
    point: TouchPoint | None = None

    def read(self) -> TouchPoint | None:
        return self.point


class StubLight(Light):
    is_stub = True

    def __init__(self) -> None:
        self.history: deque[tuple[int, int, int, bool]] = deque(maxlen=100)

    def show(self, red: int, green: int, blue: int, blink: bool = False) -> None:
        self.history.append((red, green, blue, blink))

    def close(self) -> None:
        self.show(0, 0, 0)


class StubSensors(Sensors):
    is_stub = True

    def __init__(self) -> None:
        self.values: dict[str, float] = {}

    def read(self) -> dict[str, float]:
        return dict(self.values)


class StubCamera(Camera):
    is_stub = True
    frame: Frame | None = None

    def capture(self) -> Frame:
        if self.frame is None:
            raise DeviceError("stub camera has no picture")
        return self.frame


class StubMicrophone(Microphone):
    is_stub = True

    def record(self, seconds: float) -> bytes:
        raise DeviceError("stub microphone records nothing")


class StubSpeaker(Speaker):
    is_stub = True

    def __init__(self) -> None:
        self.played: list[int] = []  # byte counts; nothing is audible

    def play(self, pcm: bytes) -> None:
        self.played.append(len(pcm))

    def silence(self) -> None:
        self.played.clear()


class StubDisplay(Display):
    is_stub = True

    def __init__(self) -> None:
        self.powered = False
        self.brightness = 1.0

    def set_power(self, on: bool) -> None:
        self.powered = on

    def set_brightness(self, level: float) -> None:
        self.brightness = min(max(level, 0.0), 1.0)

    def open(self) -> None:
        self.set_power(True)

    def close(self) -> None:
        self.set_power(False)


_STUBS = {cls.kind: cls for cls in (StubBattery, StubSideTouch, StubScreenTouch, StubLight,
                                    StubSensors, StubCamera, StubMicrophone, StubSpeaker,
                                    StubDisplay)}


def factory(kind: str):
    return lambda settings, shared: _STUBS[kind]()
