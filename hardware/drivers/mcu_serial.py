"""Side touch, battery and side light through a microcontroller on a serial port.

Protocol (ASCII lines, proposed in docs/hardware.md; firmware not written yet):
    MCU -> host   T 0|1                side touch state, repeated at least once a second
                  B <percent> 0|1      battery level and charging flag
    host -> MCU   L <r> <g> <b> 0|1    light colour and blink flag
Tested against a Linux pseudo-terminal, not against a real board.
"""
from __future__ import annotations

import os
import threading
import time
from typing import Callable

from hardware.device import Battery, BatteryReading, DeviceError, Light, SideTouch

_BAUD = (9600, 19200, 38400, 57600, 115200)


class McuLink:
    """One serial port shared by several devices."""

    def __init__(self, port: str, baud: int = 115200,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.port, self.baud, self.clock = port, baud, clock
        self._fd: int | None = None
        self._users = 0
        self._buffer = b""
        self._lock = threading.RLock()
        self.touch: tuple[bool, float] | None = None
        self.battery: tuple[BatteryReading, float] | None = None

    def acquire(self) -> None:
        with self._lock:
            if self._fd is None:
                self._open()
            self._users += 1

    def release(self) -> None:
        with self._lock:
            self._users = max(0, self._users - 1)
            if not self._users:
                self._drop()

    def _open(self) -> None:
        import termios
        import tty
        if self.baud not in _BAUD:
            raise DeviceError(f"unsupported baud rate: {self.baud}")
        fd = None
        try:
            fd = os.open(self.port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            tty.setraw(fd)
            attributes = termios.tcgetattr(fd)
            attributes[4] = attributes[5] = getattr(termios, f"B{self.baud}")
            termios.tcsetattr(fd, termios.TCSANOW, attributes)
        except (OSError, termios.error) as exc:
            if fd is not None:
                os.close(fd)
            raise DeviceError(f"cannot open {self.port}: {exc}") from exc
        self._fd, self._buffer = fd, b""
        self.touch = self.battery = None

    def _drop(self) -> None:
        if self._fd is not None:
            os.close(self._fd)
        self._fd = None
        self.touch = self.battery = None

    def _ensure(self) -> int:
        if self._fd is None:
            if not self._users:
                raise DeviceError("serial link is closed")
            self._open()  # reconnect after a failure
        return self._fd

    def poll(self) -> None:
        with self._lock:
            fd = self._ensure()
            try:
                while True:
                    chunk = os.read(fd, 512)
                    if not chunk:
                        raise OSError("port closed")
                    self._buffer += chunk
                    *lines, self._buffer = self._buffer.split(b"\n")
                    self._buffer = self._buffer[-128:]
                    for line in lines:
                        self._parse(line)
            except BlockingIOError:
                pass
            except OSError as exc:
                self._drop()
                raise DeviceError(f"serial read failed: {exc}") from exc

    def _parse(self, line: bytes) -> None:
        """Malformed lines are ignored: serial noise must never trigger anything."""
        parts = line.split()
        now = self.clock()
        if len(parts) == 2 and parts[0] == b"T" and parts[1] in (b"0", b"1"):
            self.touch = (parts[1] == b"1", now)
        elif len(parts) == 3 and parts[0] == b"B" and parts[2] in (b"0", b"1"):
            try:
                percent = float(parts[1])
            except ValueError:
                return
            if 0 <= percent <= 100:
                self.battery = (BatteryReading(percent, parts[2] == b"1"), now)

    def write(self, line: str) -> None:
        with self._lock:
            fd = self._ensure()
            try:
                os.write(fd, line.encode("ascii") + b"\n")
            except OSError as exc:
                self._drop()
                raise DeviceError(f"serial write failed: {exc}") from exc


def _link(settings, shared) -> McuLink:
    port = settings.get("port", "/dev/ttyACM0")
    links = shared.setdefault("mcu_links", {})
    if port not in links:
        links[port] = McuLink(port, settings.get("baud", 115200))
    return links[port]


class _SerialDevice:
    def __init__(self, link: McuLink, stale_s: float = 2.5) -> None:
        self.link, self.stale_s = link, stale_s
        self._held = False
        self._opened_at = 0.0

    @classmethod
    def from_settings(cls, settings, shared):
        return cls(_link(settings, shared), settings.get("stale_s", cls.default_stale))

    default_stale = 2.5

    def open(self) -> None:
        if not self._held:
            self.link.acquire()
            self._held = True
            self._opened_at = self.link.clock()

    def close(self) -> None:
        if self._held:
            self._held = False
            self.link.release()

    def _fresh(self, sample, what: str):
        """Return the value, None while waiting for the first one, or fail if silent."""
        if sample and sample[1] < self._opened_at:
            sample = None  # left over from before this device was (re)opened
        since = sample[1] if sample else self._opened_at
        if self.link.clock() - since > self.stale_s:
            raise DeviceError(f"no {what} message for {self.stale_s:g} s")
        return sample[0] if sample else None


class SerialTouch(_SerialDevice, SideTouch):
    def is_touched(self) -> bool | None:
        self.link.poll()
        return self._fresh(self.link.touch, "touch")


class SerialBattery(_SerialDevice, Battery):
    default_stale = 30.0

    def read(self) -> BatteryReading | None:
        self.link.poll()
        return self._fresh(self.link.battery, "battery")


class SerialLight(_SerialDevice, Light):
    def show(self, red: int, green: int, blue: int, blink: bool = False) -> None:
        r, g, b = (min(max(int(v), 0), 255) for v in (red, green, blue))
        self.link.write(f"L {r} {g} {b} {int(blink)}")

    def close(self) -> None:
        if self._held:
            try:
                self.show(0, 0, 0)
            except DeviceError:
                pass
        super().close()
