"""Run the hardware layer on STUB devices: battery drain, a short side touch, then a 5 s hold.

    python3 scripts/simulate_hardware.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.application import EmanApp          # noqa: E402
from core.config import Config                # noqa: E402
from core.event_types import EventType        # noqa: E402
from hardware.device import BatteryReading    # noqa: E402
from hardware.hardware_manager import HardwareManager  # noqa: E402


def main() -> int:
    config = Config.load(ROOT)
    config.get("hardware")["battery"] = {"driver": "mock", "poll_s": 0.1}
    for kind in ("side_touch", "light"):
        config.get(f"hardware.{kind}")["driver"] = "mock"
    app = EmanApp(config)
    hardware = HardwareManager(config, app.bus, app.state)
    app.services.register(hardware)
    began = time.monotonic()

    def say(text: str) -> None:
        print(f"{time.monotonic() - began:5.1f} s  {text}", flush=True)

    for kind in (EventType.BATTERY_CHANGED, EventType.TOUCH_STARTED, EventType.TOUCH_ENDED,
                 EventType.SHUTDOWN_REQUESTED):
        app.bus.subscribe(kind, lambda e: say(f"{e.type.name} {dict(e.payload)}"))
    app.start()
    battery, touch, light = (hardware.devices[k] for k in ("battery", "side_touch", "light"))
    say("SIMULATION: every device here is a stub")
    for percent in (80, 18, 7):
        battery.reading = BatteryReading(percent, False)
        time.sleep(0.5)
        say(f"light (r, g, b, blink) = {light.history[-1]}")
    say("short touch (2 s): nothing should happen")
    touch.touched = True
    time.sleep(2)
    touch.touched = False
    time.sleep(0.5)
    say("long touch: shutdown expected after 5 s")
    touch.touched = True
    deadline = time.monotonic() + 8
    while app.shutdown_reason is None and time.monotonic() < deadline:
        time.sleep(0.05)
    ok = app.shutdown_reason == "touch_hold"
    if not ok:
        say("FAILED: no shutdown")
    app.stop()
    say(f"stopped; light is now {light.history[-1]}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
