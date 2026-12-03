import threading

from core.event_bus import EventBus
from core.event_types import Event, EventType


def test_failing_handler_does_not_block_others():
    bus, seen = EventBus(), []
    bus.subscribe(EventType.USER_SPOKE, lambda e: 1 / 0)
    bus.subscribe(EventType.USER_SPOKE, seen.append)
    bus.publish(Event(EventType.USER_SPOKE, {"text": "salam"}))
    bus.drain()
    assert seen[0].payload["text"] == "salam"


def test_unsubscribe():
    bus, seen = EventBus(), []
    unsubscribe = bus.subscribe(EventType.USER_SPOKE, seen.append)
    unsubscribe()
    bus.publish(Event(EventType.USER_SPOKE))
    bus.drain()
    assert not seen


def test_threaded_delivery_and_stop():
    bus, done = EventBus(), threading.Event()
    bus.subscribe(EventType.TIMER_COMPLETED, lambda e: done.set())
    bus.start()
    bus.publish(Event(EventType.TIMER_COMPLETED))
    bus.stop()
    assert done.is_set()


def test_full_queue_reports_failure():
    bus = EventBus(max_queue=1)
    assert bus.publish(Event(EventType.USER_SPOKE))
    assert not bus.publish(Event(EventType.USER_SPOKE))
