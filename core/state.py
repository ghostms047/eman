"""The single source of truth for Eman's state."""
from __future__ import annotations

import threading
from dataclasses import dataclass, fields, replace
from typing import Any

from core.event_bus import EventBus
from core.event_types import Event, EventType


@dataclass(frozen=True)
class EmanState:
    """Immutable snapshot. Change it only through StateStore.update()."""

    current_user: str | None = None
    emotion: str = "neutral"
    mood: str = "neutral"
    emotion_intensity: float = 0.3
    attention: float = 0.0
    listening: bool = False
    speaking: bool = False
    thinking: bool = False
    current_task: str | None = None
    battery_percent: float | None = None
    battery_charging: bool | None = None
    camera_active: bool = False
    current_expression: str = "neutral"
    sitting_seconds: float = 0.0
    active_timers: tuple[str, ...] = ()
    active_reminders: tuple[str, ...] = ()
    safety_level: str = "normal"


_UNIT_FIELDS = ("emotion_intensity", "attention")


class StateStore:
    def __init__(self, bus: EventBus, initial: EmanState | None = None) -> None:
        self._bus = bus
        self._state = initial or EmanState()
        self._lock = threading.Lock()

    @property
    def snapshot(self) -> EmanState:
        return self._state

    def update(self, source: str, **changes: Any) -> EmanState:
        known = {f.name for f in fields(EmanState)}
        if unknown := set(changes) - known:
            raise KeyError(f"Unknown state fields: {sorted(unknown)}")
        for name in _UNIT_FIELDS:
            if name in changes and not 0.0 <= changes[name] <= 1.0:
                raise ValueError(f"{name} must be within 0..1")
        for name in ("active_timers", "active_reminders"):
            if name in changes:
                changes[name] = tuple(changes[name])
        # Publishing stays inside the lock so events keep the order of updates.
        with self._lock:
            changed = {k: v for k, v in changes.items() if getattr(self._state, k) != v}
            if changed:
                self._state = replace(self._state, **changed)
                self._bus.publish(Event(EventType.STATE_CHANGED, {"changes": changed}, source))
            return self._state
