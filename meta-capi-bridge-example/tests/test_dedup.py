import time

from app.dedup import TTLDedup


def test_seen_returns_false_when_unknown():
    d = TTLDedup(ttl_seconds=60)
    assert d.seen("event-1") is False


def test_mark_then_seen_returns_true():
    d = TTLDedup(ttl_seconds=60)
    d.mark("event-1")
    assert d.seen("event-1") is True


def test_seen_returns_false_after_ttl():
    d = TTLDedup(ttl_seconds=1)
    d.mark("event-1")
    time.sleep(1.1)
    assert d.seen("event-1") is False


def test_bounded_size_evicts_oldest():
    d = TTLDedup(ttl_seconds=60, max_size=3)
    for i in range(5):
        d.mark(f"event-{i}")
    # Two oldest should be evicted; latest three should remain
    assert d.seen("event-0") is False
    assert d.seen("event-1") is False
    assert d.seen("event-4") is True
    assert len(d) == 3
