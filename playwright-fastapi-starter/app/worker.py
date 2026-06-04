"""Background worker.

Pulls QuoteRequest tasks off an in-memory queue, runs them under a bounded
concurrency limit, and writes results back into a results dict.

Swap the queue and results dict for Redis Streams + Redis hash for multi-instance.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from .browser import BrowserManager
from .schemas import QuoteRequest
from .semaphore import BoundedConcurrency

log = logging.getLogger("worker")


async def _run_single(req: QuoteRequest, bm: BrowserManager) -> dict[str, Any]:
    async with bm.fresh_context() as ctx:
        page = await ctx.new_page()
        await page.goto(str(req.target), timeout=req.timeout_ms)
        if req.selector_to_wait_for:
            await page.wait_for_selector(req.selector_to_wait_for, timeout=req.timeout_ms)
        title = await page.title()
        text = await page.locator("body").inner_text()
        return {"title": title, "text_preview": text[:500]}


async def run_worker(
    queue: asyncio.Queue,
    results: dict[str, dict[str, Any]],
    bm: BrowserManager,
    concurrency: BoundedConcurrency,
) -> None:
    while True:
        task_id, req = await queue.get()
        results[task_id] = {"status": "running"}

        async def _execute(task_id: str = task_id, req: QuoteRequest = req) -> None:
            async with concurrency.slot():
                try:
                    out = await _run_single(req, bm)
                    results[task_id] = {"status": "done", "result": out}
                except Exception as e:
                    log.exception("task %s failed", task_id)
                    results[task_id] = {"status": "failed", "error": str(e)}
                finally:
                    queue.task_done()

        asyncio.create_task(_execute())
