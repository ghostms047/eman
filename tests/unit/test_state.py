import pytest

from core.event_bus import EventBus
from core.event_types import EventType
from core.state import StateStore


def test_update_publishes_only_real_changes():
    bus, seen = EventBus(), []
    bus.subscribe(EventType.STATE_CHANGED, seen.append)
    store = StateStore(bus)
    store.update("t", emotion="happy")
    store.update("t", emotion="happy")
    bus.drain()
    assert store.snapshot.emotion == "happy" and len(seen) == 1


@pytest.mark.parametrize("changes,error", [({"nope": 1}, KeyError), ({"attention": 2.0}, ValueError)])
def test_invalid_updates_rejected(changes, error):
    with pytest.raises(error):
        StateStore(EventBus()).update("t", **changes)
