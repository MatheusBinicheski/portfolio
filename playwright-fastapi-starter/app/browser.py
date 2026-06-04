"""Playwright browser lifecycle.

One browser process for the lifetime of the worker; one fresh context per task.
"""

from __future__ import annotations

import contextlib
from typing import AsyncIterator

from playwright.async_api import Browser, BrowserContext, async_playwright


class BrowserManager:
    """Owns the single Playwright browser instance for the process."""

    def __init__(self, headless: bool = True):
        self._headless = headless
        self._pw = None
        self._browser: Browser | None = None

    async def start(self) -> None:
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(
            headless=self._headless,
            args=["--disable-dev-shm-usage", "--no-sandbox"],
        )

    async def stop(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()
        self._browser = None
        self._pw = None

    @contextlib.asynccontextmanager
    async def fresh_context(self) -> AsyncIterator[BrowserContext]:
        if not self._browser:
            raise RuntimeError("BrowserManager.start() not called.")
        ctx = await self._browser.new_context(
            viewport={"width": 1366, "height": 768},
            locale="en-US",
        )
        try:
            yield ctx
        finally:
            await ctx.close()
