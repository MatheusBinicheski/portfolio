# playwright-fastapi-starter

A production-shaped starter for **"FastAPI front-door + Playwright worker"** services. This is the pattern I've reused across several insurance-quoting automations and lead-enrichment pipelines.

The goal isn't to give you a one-file scraper that breaks the moment you scale. It's to give you the shape of a service that survives:

- Long-tail scraping latencies (sites that take 8–25s to render their forms).
- Memory pressure when you run too many Chromium contexts at once.
- A scraper crash that should **not** take the API down.
- A queue of background tasks that should outlive the HTTP request.

## What you get

```
app/
  main.py              # FastAPI: POST /quote → enqueue task → return task_id
  worker.py            # Background worker pulling from the queue
  browser.py           # Playwright context lifecycle (one browser, many contexts)
  semaphore.py         # Concurrency bound (the most important file in the repo)
  schemas.py           # Pydantic request/response
examples/
  scrape_quotes.py     # Example use of the worker against a public quote-of-the-day site
Dockerfile
docker-compose.yml
pyproject.toml
```

## The two design decisions that matter

### 1. One browser, many contexts

Spawning a fresh Chromium per request will eat ~150 MB each. Within 20 minutes you'll OOM your container. Instead, `browser.py` keeps one long-lived browser process and creates a fresh **browser context** per task — contexts share the same process but are isolated for cookies/storage. Tear down the context after each task; keep the browser warm.

### 2. Bounded concurrency

`semaphore.py` wraps the worker in an `asyncio.Semaphore`. Pick the value based on your container memory budget, not on what feels "fast." On a 1 GB Railway container, `Semaphore(2)` is usually the right answer. `Semaphore(8)` will OOM. Trust me on this one — I learned it the hard way on the Blend Seguros multi-carrier scraper.

## How requests flow

```
POST /quote
   │
   ▼
┌─────────────────┐   enqueue (in-memory or Redis)   ┌─────────────────┐
│  FastAPI route  │ ──────────────────────────────▶ │   asyncio queue │
└─────────────────┘                                 └─────────────────┘
        │                                                   │
        │ 200 OK { task_id }                                │
        ▼                                                   ▼
   Client polls /quote/{id}                       ┌─────────────────────┐
                                                  │  Worker loop        │
                                                  │  (Semaphore-bound)  │
                                                  └─────────────────────┘
                                                            │
                                                            ▼
                                                  Playwright browser ctx
                                                  → fill form, submit
                                                  → parse result
                                                            │
                                                            ▼
                                                  results[task_id] = ...
```

In production swap the in-memory queue for Redis Streams or a real broker. The shape stays the same.

## Running it

```bash
pip install -e .
playwright install chromium

uvicorn app.main:app --reload
```

In another terminal:

```bash
curl -X POST localhost:8000/quote -d '{"target":"https://example.com"}' -H 'Content-Type: application/json'
# → {"task_id": "..."}
curl localhost:8000/quote/<task_id>
# → {"status":"done", "result": {...}}
```

## With Docker

```bash
docker compose up --build
```

The provided Dockerfile uses the `mcr.microsoft.com/playwright/python` base image, which ships Chromium pre-installed — much faster cold starts than `pip install playwright + playwright install` on every build.
