# Hardware risks to resolve before Phase 2/5

1. **VRAM.** A 14B model at Q4_K_M is roughly 9 GB of weights, more than the
   RTX 4060's 8 GB before context, STT or vision. Options: partial GPU offload
   (slower), a smaller quantisation (lower quality, Persian especially), or an
   8B model until a GPU upgrade. Benchmark before choosing.
2. **Galaxy S24 front camera module.** A bare phone camera module is unlikely to
   connect to a desktop motherboard. A USB (UVC) camera, or the whole phone as a
   webcam over USB, is the practical route.
3. **Smartwatch display.** A bare panel needs a matching driver board
   (often MIPI DSI or SPI). The exact panel model is needed.
4. **Battery and touch light.** A desktop CPU/GPU on battery needs a suitable
   power design; reading battery level and touch will likely need a
   microcontroller over USB serial. Lithium packs need proper protection circuitry.

## Hardware layer

`HardwareManager` opens the configured devices, polls touch and battery, drives
the side light and switches outputs off on shutdown. A failed device is marked
unavailable and retried; it is never replaced by a stub. Choose drivers in
`config/hardware.local.json`.

| Device | Drivers | Notes |
|---|---|---|
| display | mock | real driver waits for the panel model |
| camera | mock, ffmpeg | one frame per call (V4L2) |
| microphone, speaker | mock, alsa | arecord / aplay |
| touch, light | mock, serial | microcontroller, protocol below |
| battery | mock, serial, sysfs | |
| sensors | mock, sysfs | thermal zones |

`mock` drivers are development stubs. No real driver has run on Eman's hardware.

    {"touch": {"driver": "serial", "port": "/dev/ttyACM0"},
     "light": {"driver": "serial", "port": "/dev/ttyACM0"},
     "battery": {"driver": "serial", "port": "/dev/ttyACM0"}}

## Microcontroller serial protocol (proposal, firmware not written)

115200 baud, ASCII, one message per line.

| Direction | Message | Meaning |
|---|---|---|
| board to PC | `T 0` / `T 1` | touch state; on change and at least once a second |
| board to PC | `B <0-100> <0/1>` | battery percent and charging; at least every 10 s |
| PC to board | `L <r> <g> <b> <0/1>` | light colour (0-255) and blink; repeated every 2 s |

The user running Eman needs access to the port (often the `dialout` group).

## Shutdown by touch

A continuous 5 s touch publishes `SHUTDOWN_REQUESTED`; state is saved to
`data/state.json`, then outputs are switched off. Short touches, contact
flicker, a sensor already pressed at start-up and sensor faults do not trigger
it. This stops Eman only. To also power off the computer set
`"power_off_command": ["systemctl", "poweroff"]` and give the service
permission to run it. The board should also have a hardware way to cut power in
case the software hangs.
