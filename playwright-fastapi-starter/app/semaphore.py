"""Concurrency-bound execution.

The single most important knob in a Playwright-driven service.
Too high → OOM. Too low → idle CPU. Tune empirically against your real workload.

Rule of thumb for tuning:
- Each Playwright **context** under chromium uses ~80–150 MB of RSS.
- Plus baseline browser process: ~200 MB.
- Plus your Python process: ~80 MB.
- Plus a generous 25% safety margin.

So on a 1 GB container:
    (1024 - 200 - 80) * 0.75 / 120  ≈  4.6  →  Semaphore(4) max, Semaphore(2) safe.
"""

from __future__ import annotations

import asyncio
import contextlib
from typing import AsyncIterator


class BoundedConcurrency:
    def __init__(self, max_in_flight: int):
        if max_in_flight < 1:
            raise ValueError("max_in_flight must be >= 1")
        self._sem = asyncio.Semaphore(max_in_flight)
        self._max = max_in_flight
        self._in_flight = 0

    @property
    def in_flight(self) -> int:
        return self._in_flight

    @property
    def capacity(self) -> int:
        return self._max

    @contextlib.asynccontextmanager
    async def slot(self) -> AsyncIterator[None]:
        await self._sem.acquire()
        self._in_flight += 1
        try:
            yield
        finally:
            self._in_flight -= 1
            self._sem.release()
