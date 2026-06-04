"""event_id deduplication with TTL.

In-memory by default — swap for Redis in multi-instance deployments.
The TTL must outlast your retry window (postbacks can come 4+ hours later).
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict


class TTLDedup:
    """Thread-safe, bounded, TTL-keyed dedup set.

    O(1) for both `seen` and `mark`. Eviction is lazy on access, so a long
    period of idleness will keep stale entries in memory until the next touch.
    For tight memory budgets, run `prune()` from a periodic worker.
    """

    def __init__(self, ttl_seconds: int = 6 * 3600, max_size: int = 100_000):
        self._ttl = ttl_seconds
        self._max = max_size
        self._store: "OrderedDict[str, float]" = OrderedDict()
        self._lock = threading.Lock()

    def seen(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            expiry = self._store.get(key)
            if expiry is None:
                return False
            if expiry < now:
                self._store.pop(key, None)
                return False
            return True

    def mark(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            self._store[key] = now + self._ttl
            self._store.move_to_end(key)
            while len(self._store) > self._max:
                self._store.popitem(last=False)

    def prune(self) -> int:
        now = time.monotonic()
        removed = 0
        with self._lock:
            for k in list(self._store.keys()):
                if self._store[k] < now:
                    self._store.pop(k, None)
                    removed += 1
                else:
                    break  # OrderedDict insert order ≈ expiry order
        return removed

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)
