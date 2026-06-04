"""FastAPI front-door for the Playwright worker."""

from __future__ import annotations

import asyncio
import os
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from .browser import BrowserManager
from .schemas import QuoteRequest, QuoteStatus
from .semaphore import BoundedConcurrency
from .worker import run_worker

CONCURRENCY = int(os.environ.get("WORKER_CONCURRENCY", "2"))

queue: asyncio.Queue = asyncio.Queue()
results: dict[str, dict] = {}
bm = BrowserManager(headless=True)
concurrency = BoundedConcurrency(CONCURRENCY)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await bm.start()
    worker_task = asyncio.create_task(run_worker(queue, results, bm, concurrency))
    try:
        yield
    finally:
        worker_task.cancel()
        await bm.stop()


app = FastAPI(title="playwright-fastapi-starter", lifespan=lifespan)


@app.get("/healthz")
async def healthz() -> dict[str, int | str]:
    return {
        "status": "ok",
        "queue_size": queue.qsize(),
        "in_flight": concurrency.in_flight,
        "capacity": concurrency.capacity,
    }


@app.post("/quote", response_model=QuoteStatus)
async def enqueue(req: QuoteRequest) -> QuoteStatus:
    task_id = uuid.uuid4().hex
    results[task_id] = {"status": "queued"}
    await queue.put((task_id, req))
    return QuoteStatus(task_id=task_id, status="queued")


@app.get("/quote/{task_id}", response_model=QuoteStatus)
async def status(task_id: str) -> QuoteStatus:
    s = results.get(task_id)
    if not s:
        raise HTTPException(status_code=404, detail="unknown task_id")
    return QuoteStatus(task_id=task_id, **s)
