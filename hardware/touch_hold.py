"""Decides when a continuous touch means "turn off". Pure logic, no hardware."""
from __future__ import annotations


class HoldDetector:
    def __init__(self, hold_s: float = 5.0, release_debounce_s: float = 0.15) -> None:
        if hold_s <= 0:
            raise ValueError("hold_s must be positive")
        self.hold_s, self.debounce_s = hold_s, release_debounce_s
        self.reset()

    def reset(self) -> None:
        """Forget any touch. A release must be seen before a new hold can count."""
        self.armed = False
        self.started: float | None = None
        self._released: float | None = None
        self.fired = False

    def update(self, touched: bool, now: float) -> bool:
        """Return True exactly once, when a hold reaches the required duration."""
        if touched:
            self._released = None
            if not self.armed:
                return False  # already pressed at start-up or after a fault
            if self.started is None:
                self.started, self.fired = now, False
            if not self.fired and now - self.started >= self.hold_s:
                self.fired = True
                return True
        elif self.started is None:
            self.armed = True
        else:
            if self._released is None:
                self._released = now
            if now - self._released >= self.debounce_s:  # not just contact flicker
                self.started = self._released = None
                self.armed = True
        return False

    @property
    def holding(self) -> bool:
        return self.started is not None
