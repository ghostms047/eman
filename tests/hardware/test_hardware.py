import os
import stat
import sys
from pathlib import Path

import pytest

from core.application import EmanApp
from core.config import Config, ConfigError
from core.event_types import EventType
from core.persistence import StatePersistence
from hardware.device import BatteryReading, DeviceError, DeviceStatus, TouchPoint
from hardware.drivers import default_registry, linux, mcu_serial
from hardware.hardware_manager import HardwareManager
from hardware.indicator import light_for
from hardware.power import power_off
from hardware.screen import active_surface
from hardware.touch_hold import HoldDetector

ROOT = Path(__file__).resolve().parents[2]


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


def make(**overrides):
    config = Config.load(ROOT)
    section = config.get("hardware")
    section.update(overrides)
    app = EmanApp(config)
    clock = Clock()
    manager = HardwareManager(config, app.bus, app.state, clock=clock)
    events = []
    for kind in EventType:
        app.bus.subscribe(kind, events.append)
    manager.start(threaded=False)
    return app, manager, clock, events


def step(app, manager, clock, seconds):
    for _ in range(round(seconds / 0.05)):
        clock.now += 0.05
        manager.poll()
    app.bus.drain()


def names(events):
    return [e.type for e in events]


def test_short_touch_ignored_long_hold_shuts_down_once():
    app, manager, clock, events = make()
    step(app, manager, clock, 0.2)
    touch = manager.devices["side_touch"]
    touch.touched = True
    step(app, manager, clock, 4.5)
    touch.touched = False
    step(app, manager, clock, 0.5)
    assert EventType.SHUTDOWN_REQUESTED not in names(events)
    touch.touched = True
    step(app, manager, clock, 9)
    assert names(events).count(EventType.SHUTDOWN_REQUESTED) == 1
    assert app.shutdown_reason == "touch_hold"


def test_hold_survives_flicker_but_needs_initial_release():
    hold = HoldDetector(5.0, 0.15)
    assert not any(hold.update(True, t / 10) for t in range(100))  # stuck from start
    hold.update(False, 10.0)
    hold.update(True, 10.1)
    hold.update(False, 12.0)
    hold.update(True, 12.05)  # flicker
    assert hold.update(True, 15.2)


def test_faulty_touch_never_completes_a_hold():
    app, manager, clock, events = make()
    step(app, manager, clock, 0.2)
    touch = manager.devices["side_touch"]
    touch.touched = True
    step(app, manager, clock, 3)

    def broken():
        raise DeviceError("unplugged")

    touch.is_touched = broken
    step(app, manager, clock, 5)
    assert manager.status["side_touch"] is DeviceStatus.UNAVAILABLE
    assert EventType.SHUTDOWN_REQUESTED not in names(events)


def test_stubs_are_labelled_and_invent_nothing():
    app, manager, clock, _ = make()
    step(app, manager, clock, 6)
    assert set(manager.status.values()) == {DeviceStatus.STUB}
    assert app.state.snapshot.battery_percent is None


def test_battery_reaches_state_and_light_and_light_goes_off():
    app, manager, clock, events = make()
    manager.devices["battery"].reading = BatteryReading(8, False)
    step(app, manager, clock, 6)
    light = manager.devices["light"]
    assert app.state.snapshot.battery_percent == 8
    assert light.history[-1] == (255, 0, 0, True)
    assert EventType.BATTERY_CHANGED in names(events)
    manager.stop()
    assert light.history[-1] == (0, 0, 0, False)


@pytest.mark.parametrize("reading,colour", [
    (None, (40, 40, 40)), (BatteryReading(80, False), (0, 255, 145)),
    (BatteryReading(15, False), (255, 150, 0)), (BatteryReading(5, True), (40, 120, 255))])
def test_light_colours(reading, colour):
    assert light_for(reading, False)[:3] == colour


def test_unknown_driver_is_unavailable_not_replaced():
    app, manager, _, _ = make(camera={"driver": "nonsense"})
    assert manager.status["camera"] is DeviceStatus.UNAVAILABLE
    assert "camera" not in manager.devices
    assert manager.status["display"] is DeviceStatus.STUB


def test_sysfs_battery_and_recovery(tmp_path):
    app, manager, clock, _ = make(battery={"driver": "sysfs", "root": str(tmp_path), "poll_s": 1})
    assert manager.status["battery"] is DeviceStatus.UNAVAILABLE
    (tmp_path / "BAT0").mkdir()
    (tmp_path / "BAT0" / "capacity").write_text("64\n")
    (tmp_path / "BAT0" / "status").write_text("Discharging\n")
    step(app, manager, clock, 12)  # past the retry interval
    assert manager.status["battery"] is DeviceStatus.OK
    assert app.state.snapshot.battery_percent == 64


def test_sysfs_sensors(tmp_path):
    (tmp_path / "thermal_zone0").mkdir()
    (tmp_path / "thermal_zone0" / "temp").write_text("48500\n")
    assert linux.SysfsSensors(tmp_path).read() == {"thermal_zone0": 48.5}


@pytest.mark.skipif(sys.platform != "linux", reason="needs a Linux pseudo-terminal")
def test_serial_microcontroller():
    host, device = os.openpty()
    clock = Clock()
    link = mcu_serial.McuLink(os.ttyname(device), clock=clock)
    touch, battery, light = (cls(link) for cls in
                             (mcu_serial.SerialTouch, mcu_serial.SerialBattery,
                              mcu_serial.SerialLight))
    for d in (touch, battery, light):
        d.open()
    try:
        os.write(host, b"garbage\nT 7\nB 999 0\nB 55 1\nT ")
        assert touch.is_touched() is None  # nothing valid received yet
        os.write(host, b"1\n")
        assert touch.is_touched() is True
        assert battery.read() == BatteryReading(55, True)
        light.show(300, 5, -1, True)
        assert os.read(host, 64) == b"L 255 5 0 1\n"
        clock.now += 3  # microcontroller went silent while "touched"
        with pytest.raises(DeviceError):
            touch.is_touched()
        touch.close()
        touch.open()
        assert touch.is_touched() is None  # the old "touched" is not reused
    finally:
        for d in (touch, battery, light):
            d.close()
        os.close(host)
        os.close(device)


def test_missing_serial_port():
    with pytest.raises(DeviceError):
        mcu_serial.SerialTouch(mcu_serial.McuLink("/dev/does-not-exist")).open()


@pytest.mark.skipif(os.name != "posix", reason="uses shell scripts")
def test_audio_and_camera_commands(tmp_path):
    def fake(name, body):
        path = tmp_path / name
        path.write_text("#!/bin/sh\n" + body + "\n")
        path.chmod(path.stat().st_mode | stat.S_IXUSR)
        return str(path)

    microphone = linux.AlsaMicrophone(command=fake("arecord", "printf abcd"))
    microphone.open()
    assert microphone.record(0.1) == b"abcd"
    linux.AlsaSpeaker(command=fake("aplay", "cat >/dev/null")).play(b"\0\0")
    camera = linux.FfmpegCamera("/dev/null", 2, 1, command=fake("ffmpeg", "printf 123456"))
    camera.open()
    assert camera.capture().rgb == b"123456"
    with pytest.raises(DeviceError):
        linux.AlsaSpeaker(command=fake("bad", "cat >/dev/null; exit 1")).play(b"\0\0")


def test_registry_rejects_duplicates():
    registry = default_registry()
    with pytest.raises(ValueError):
        registry.register("light", "mock", lambda s, x: None)


def test_state_saved_and_restored(tmp_path):
    path = tmp_path / "state.json"
    app = EmanApp(Config.load(ROOT))
    first = StatePersistence(app.state, path)
    first.start()
    app.state.update("test", mood="calm", active_timers=["tea"])
    first.stop()
    fresh = EmanApp(Config.load(ROOT))
    StatePersistence(fresh.state, path).start()
    assert fresh.state.snapshot.mood == "calm"
    assert fresh.state.snapshot.active_timers == ("tea",)
    path.write_text("{broken")
    StatePersistence(fresh.state, path).start()
    assert path.with_suffix(".bad").exists()


def test_power_off_is_opt_in_and_only_for_touch():
    calls = []
    run = lambda command, **_: calls.append(command)
    assert not power_off(None, "touch_hold", run)
    assert not power_off(["off"], None, run)
    assert power_off(["off"], "touch_hold", run) and calls == [["off"]]


def test_only_the_active_surface_is_opened():
    config = Config.load(ROOT)
    surfaces = config.get("hardware.screen.surfaces")
    surfaces["back"] = {"resolution": [266, 223], "display": {"driver": "nonsense"},
                        "touch": {"driver": "nonsense"}}
    app = EmanApp(config)
    manager = HardwareManager(config, app.bus, app.state)
    manager.start(threaded=False)
    assert manager.surface.name == "front"
    assert not manager.errors  # the unused side is never created
    assert {"display", "screen_touch"} <= set(manager.devices)


def test_configured_resolution_matches_the_face():
    config = Config.load(ROOT)
    surface = active_surface(config)
    assert [surface.width, surface.height] == config.get("face.display_resolution")


def test_screen_touch_events_and_never_shuts_down():
    app, manager, clock, events = make()
    screen = manager.devices["screen_touch"]
    screen.point = TouchPoint(0.5, 0.25)
    step(app, manager, clock, 8)  # far longer than the side-touch hold
    screen.point = TouchPoint(1.4, 0.5)
    step(app, manager, clock, 0.1)
    screen.point = None
    step(app, manager, clock, 0.1)
    seen = [e for e in events if e.type.name.startswith("SCREEN_TOUCH")]
    assert [e.type.name.rsplit("_", 1)[1] for e in seen] == ["STARTED", "MOVED", "ENDED"]
    assert seen[0].payload["surface"] == "front"
    assert seen[1].payload["x"] == 1.0 and not seen[2].payload["cancelled"]
    assert EventType.SHUTDOWN_REQUESTED not in names(events)


def test_screen_fault_cancels_touch():
    app, manager, clock, events = make()
    screen = manager.devices["screen_touch"]
    screen.point = TouchPoint(0.1, 0.1)
    step(app, manager, clock, 0.1)

    def broken():
        raise DeviceError("panel gone")

    screen.read = broken
    step(app, manager, clock, 0.1)
    ended = [e for e in events if e.type is EventType.SCREEN_TOUCH_ENDED]
    assert len(ended) == 1 and ended[0].payload["cancelled"]


def test_bad_screen_setting_leaves_other_devices_running():
    app, manager, _, _ = make(screen={"active_surface": "missing", "surfaces": {}})
    assert manager.status["display"] is DeviceStatus.UNAVAILABLE
    assert manager.status["side_touch"] is DeviceStatus.STUB
    with pytest.raises(ConfigError):
        active_surface(manager.config)
