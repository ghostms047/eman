"""Thread-safe publish/subscribe bus with a single dispatcher thread.

Publishers never run subscriber code, so a slow or failing subscriber cannot
break the publisher. Handlers should be quick; long work belongs in the
subscriber's own thread.
"""
from __future__ import annotations

import logging
import queue
import threading
from typing import Callable

from core.event_types import Event, EventType

log = logging.getLogger(__name__)
Handler = Callable[[Event], None]
_STOP = object()


class EventBus:
    def __init__(self, max_queue: int = 10_000) -> None:
        self._handlers: dict[EventType, list[Handler]] = {}
        self._lock = threading.Lock()
        self._queue: queue.Queue = queue.Queue(maxsize=max_queue)
        self._thread: threading.Thread | None = None

    def subscribe(self, event_type: EventType, handler: Handler) -> Callable[[], None]:
        with self._lock:
            self._handlers.setdefault(event_type, []).append(handler)

        def unsubscribe() -> None:
            with self._lock:
                handlers = self._handlers.get(event_type, [])
                if handler in handlers:
                    handlers.remove(handler)

        return unsubscribe

    def publish(self, event: Event) -> bool:
        """Queue an event. Returns False (and logs) if the queue is full."""
        try:
            self._queue.put_nowait(event)
            return True
        except queue.Full:
            log.error("Event queue full; dropped %s from %s", event.type.name, event.source)
            return False

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="event-bus", daemon=True)
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        """Deliver everything already queued, then stop."""
        if not self._thread:
            return
        self._queue.put(_STOP)
        self._thread.join(timeout)
        if self._thread.is_alive():
            log.error("Event bus did not stop within %.1fs", timeout)
        else:
            self._thread = None

    def drain(self) -> None:
        """Synchronously dispatch queued events (for tests; bus must be stopped)."""
        if self._thread:
            raise RuntimeError("drain() requires a stopped bus")
        while not self._queue.empty():
            item = self._queue.get_nowait()
            if item is not _STOP:
                self._dispatch(item)

    def _run(self) -> None:
        while (item := self._queue.get()) is not _STOP:
            self._dispatch(item)

    def _dispatch(self, event: Event) -> None:
        with self._lock:
            handlers = list(self._handlers.get(event.type, ()))
        for handler in handlers:
            try:
                handler(event)
            except Exception:
                log.exception("Handler %r failed on %s", handler, event.type.name)
