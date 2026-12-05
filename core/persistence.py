"""Saves the few state fields that should survive a restart."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from core.service import Service
from core.state import StateStore

log = logging.getLogger(__name__)
SAVED = ("current_user", "mood", "current_task", "sitting_seconds",
         "active_timers", "active_reminders")


class StatePersistence(Service):
    """Register after other services so it saves before they stop."""
    name = "state_persistence"

    def __init__(self, state: StateStore, path: Path) -> None:
        self.state, self.path = state, path
        self._started = False

    def start(self) -> None:
        self._started = True
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.state.update(self.name, **{k: data[k] for k in SAVED if k in data})
        except (OSError, ValueError, TypeError, KeyError):
            log.exception("Saved state is unreadable; starting fresh")
            try:
                os.replace(self.path, self.path.with_suffix(".bad"))
            except OSError:
                log.error("Could not set the bad state file aside")

    def stop(self) -> None:
        if self._started:
            self.save()

    def save(self) -> None:
        snapshot = self.state.snapshot
        data = {name: getattr(snapshot, name) for name in SAVED}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, self.path)  # a power cut leaves the old or the new file
