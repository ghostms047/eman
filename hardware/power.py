"""Optional machine power-off after Eman has stopped cleanly. Disabled by default."""
from __future__ import annotations

import logging
import subprocess

log = logging.getLogger(__name__)


def power_off(command: list[str] | None, reason: str | None, run=subprocess.run) -> bool:
    """Run the configured command only for a deliberate touch-hold shutdown."""
    if not command or reason != "touch_hold":
        return False
    try:
        run(command, check=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        log.exception("Power-off command failed")
        return False
    return True
