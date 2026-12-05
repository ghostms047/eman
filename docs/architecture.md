# Architecture

    LLM -> intent/tool call -> service layer -> hardware abstraction -> hardware
    AI -> emotion state -> emotion engine -> expression state -> face engine -> display

- `core/` owns the event bus, the single `StateStore`, configuration and service lifecycle.
- Subsystems talk through events and never import each other's internals.
- `hardware/` is the only code that touches devices (docs/hardware.md).
- Python holds business logic. C++/QML (`face_engine/`, `ui/`) will run as a
  separate process, fed over a local Unix socket (`communication/`).
- Timers (`tasks/`) and safety (`safety/`) must work without the LLM.
- Offline: `offline/network_guard.py` catches Python-level access;
  `scripts/eman.service` enforces it at OS level.
