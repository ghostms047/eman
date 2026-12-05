"""Built-in drivers. A configured driver that fails is never replaced by a stub."""
from __future__ import annotations

from hardware.device_registry import KINDS, DeviceRegistry
from hardware.drivers import linux, mcu_serial, stubs


def default_registry() -> DeviceRegistry:
    registry = DeviceRegistry()
    for kind in KINDS:
        registry.register(kind, "mock", stubs.factory(kind))
    registry.register("battery", "sysfs", linux.SysfsBattery.from_settings)
    registry.register("sensors", "sysfs", linux.SysfsSensors.from_settings)
    registry.register("camera", "ffmpeg", linux.FfmpegCamera.from_settings)
    registry.register("microphone", "alsa", linux.AlsaMicrophone.from_settings)
    registry.register("speaker", "alsa", linux.AlsaSpeaker.from_settings)
    registry.register("side_touch", "serial", mcu_serial.SerialTouch.from_settings)
    registry.register("battery", "serial", mcu_serial.SerialBattery.from_settings)
    registry.register("light", "serial", mcu_serial.SerialLight.from_settings)
    return registry
