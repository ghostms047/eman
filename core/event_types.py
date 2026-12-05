"""Event types shared by all subsystems."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from types import MappingProxyType
from typing import Any, Mapping


class EventType(Enum):
    USER_DETECTED = auto()
    USER_RECOGNIZED = auto()
    USER_SPOKE = auto()
    STT_COMPLETED = auto()
    AI_RESPONSE_STARTED = auto()
    AI_RESPONSE_COMPLETED = auto()
    TTS_STARTED = auto()
    TTS_COMPLETED = auto()
    EMOTION_CHANGED = auto()
    FACE_CHANGED = auto()
    TIMER_CREATED = auto()
    TIMER_COMPLETED = auto()
    REMINDER_TRIGGERED = auto()
    BATTERY_CHANGED = auto()
    TOUCH_STARTED = auto()
    TOUCH_ENDED = auto()
    SHUTDOWN_REQUESTED = auto()
    SITTING_STARTED = auto()
    BREAK_REQUIRED = auto()
    SAFETY_EVENT = auto()
    STATE_CHANGED = auto()
    SERVICE_FAILED = auto()
    NETWORK_VIOLATION = auto()
    SYSTEM_READY = auto()
    SPEAK_REQUESTED = auto()
    DEVICE_STATUS_CHANGED = auto()
    SCREEN_TOUCH_STARTED = auto()
    SCREEN_TOUCH_MOVED = auto()
    SCREEN_TOUCH_ENDED = auto()


@dataclass(frozen=True)
class Event:
    type: EventType
    payload: Mapping[str, Any] = field(default_factory=dict)
    source: str = "unknown"
    timestamp: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        object.__setattr__(self, "payload", MappingProxyType(dict(self.payload)))
