"""Linux drivers using sysfs and local command-line tools.

Tested against fake sysfs trees and fake commands only, not on Eman's hardware.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from hardware.device import (Battery, BatteryReading, Camera, DeviceError, Frame, Microphone,
                             Sensors, Speaker)


def _text(path: Path) -> str:
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError) as exc:
        raise DeviceError(f"cannot read {path}: {exc}") from exc


class SysfsBattery(Battery):
    def __init__(self, root: Path = Path("/sys/class/power_supply")) -> None:
        self.root = root
        self.path: Path | None = None

    @classmethod
    def from_settings(cls, settings, shared):
        return cls(Path(settings.get("root", "/sys/class/power_supply")))

    def open(self) -> None:
        found = sorted(self.root.glob("BAT*"))
        if not found:
            raise DeviceError(f"no battery under {self.root}")
        self.path = found[0]
        self.read()

    def read(self) -> BatteryReading:
        if self.path is None:
            raise DeviceError("battery is not open")
        try:
            percent = float(_text(self.path / "capacity"))
        except ValueError as exc:
            raise DeviceError(f"bad battery capacity: {exc}") from exc
        status = _text(self.path / "status")
        charging = {"Charging": True, "Full": True, "Discharging": False}.get(status)
        return BatteryReading(min(max(percent, 0.0), 100.0), charging)


class SysfsSensors(Sensors):
    """Temperatures in degrees Celsius from the kernel thermal zones."""

    def __init__(self, root: Path = Path("/sys/class/thermal")) -> None:
        self.root = root

    @classmethod
    def from_settings(cls, settings, shared):
        return cls(Path(settings.get("root", "/sys/class/thermal")))

    def open(self) -> None:
        if not self.read():
            raise DeviceError(f"no readable thermal zone under {self.root}")

    def read(self) -> dict[str, float]:
        values = {}
        for zone in sorted(self.root.glob("thermal_zone*")):
            try:
                values[zone.name] = int(_text(zone / "temp")) / 1000
            except (DeviceError, ValueError):
                continue  # one broken zone must not hide the others
        return values


def _require(command: str) -> None:
    if not shutil.which(command):
        raise DeviceError(f"command not found: {command}")


def _run(args: list[str], timeout: float, data: bytes | None = None) -> bytes:
    try:
        result = subprocess.run(args, input=data, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise DeviceError(f"{args[0]} failed: {exc}") from exc
    if result.returncode:
        raise DeviceError(f"{args[0]}: {result.stderr.decode(errors='replace').strip()[-300:]}")
    return result.stdout


class FfmpegCamera(Camera):
    """One still frame per call. Continuous capture belongs to the vision phase."""

    def __init__(self, device: str, width: int, height: int, command: str = "ffmpeg") -> None:
        self.device, self.width, self.height, self.command = device, width, height, command

    @classmethod
    def from_settings(cls, settings, shared):
        return cls(settings.get("device", "/dev/video0"), settings.get("width", 640),
                   settings.get("height", 480), settings.get("command", "ffmpeg"))

    def open(self) -> None:
        _require(self.command)
        if not Path(self.device).exists():
            raise DeviceError(f"no camera at {self.device}")

    def capture(self) -> Frame:
        data = _run([self.command, "-loglevel", "error", "-f", "v4l2", "-i", self.device,
                     "-frames:v", "1", "-vf", f"scale={self.width}:{self.height}",
                     "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], timeout=10)
        if len(data) != self.width * self.height * 3:
            raise DeviceError(f"camera returned {len(data)} bytes")
        return Frame(self.width, self.height, data)


def _pcm_args(command: str, device: str, rate: int) -> list[str]:
    return [command, "-q", "-D", device, "-t", "raw", "-f", "S16_LE", "-c", "1", "-r", str(rate)]


class AlsaMicrophone(Microphone):
    def __init__(self, device: str = "default", rate: int = 16000, command: str = "arecord") -> None:
        self.device, self.rate, self.command = device, rate, command

    @classmethod
    def from_settings(cls, settings, shared):
        return cls(settings.get("device", "default"), settings.get("rate", 16000),
                   settings.get("command", "arecord"))

    def open(self) -> None:
        _require(self.command)
        self.record(0.1)  # proves the capture device answers

    def record(self, seconds: float) -> bytes:
        samples = max(1, int(seconds * self.rate))
        args = _pcm_args(self.command, self.device, self.rate) + ["-s", str(samples)]
        return _run(args, timeout=seconds + 5)


class AlsaSpeaker(Speaker):
    def __init__(self, device: str = "default", rate: int = 22050, command: str = "aplay") -> None:
        self.device, self.rate, self.command = device, rate, command
        self._playing: subprocess.Popen | None = None

    @classmethod
    def from_settings(cls, settings, shared):
        return cls(settings.get("device", "default"), settings.get("rate", 22050),
                   settings.get("command", "aplay"))

    def open(self) -> None:
        _require(self.command)

    def play(self, pcm: bytes) -> None:
        """Blocks until finished; silence() from another thread cuts it off."""
        try:
            process = subprocess.Popen(_pcm_args(self.command, self.device, self.rate),
                                       stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL)
        except OSError as exc:
            raise DeviceError(f"{self.command} failed: {exc}") from exc
        self._playing = process
        process.communicate(pcm)
        interrupted = self._playing is not process
        self._playing = None
        if process.returncode and not interrupted:
            raise DeviceError(f"{self.command} exited with {process.returncode}")

    def silence(self) -> None:
        process, self._playing = self._playing, None
        if process and process.poll() is None:
            process.kill()

    def close(self) -> None:
        self.silence()
