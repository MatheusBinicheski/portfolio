"""FastAPI app that receives checkout postbacks and forwards to Meta CAPI."""

from __future__ import annotations

from collections import deque
from typing import Any

from fastapi import FastAPI, HTTPException, Request

from .capi_client import CAPIClient, build_event
from .dedup import TTLDedup
from .schemas import Postback

app = FastAPI(title="meta-capi-bridge-example", version="0.1.0")

dedup = TTLDedup(ttl_seconds=6 * 3600)
capi = CAPIClient()

# In-memory observability buffers. In production these belong in Redis or a log sink.
_raw_in: deque[dict[str, Any]] = deque(maxlen=50)
_raw_out: deque[dict[str, Any]] = deque(maxlen=50)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok", "dedup_size": str(len(dedup))}


@app.post("/postback")
async def postback(req: Request) -> dict[str, Any]:
    body = await req.json()
    _raw_in.append(body)

    try:
        p = Postback.model_validate(body)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    if dedup.seen(p.event_id):
        return {"status": "duplicate", "event_id": p.event_id}

    event = build_event(p)
    status, response = await capi.send(event)

    _raw_out.append({"status": status, "response": response, "event_id": p.event_id})

    if 200 <= status < 300:
        dedup.mark(p.event_id)
        return {"status": "forwarded", "event_id": p.event_id, "meta_status": status}

    raise HTTPException(status_code=502, detail={"meta_status": status, "meta_response": response})


@app.get("/raw")
def raw() -> list[dict[str, Any]]:
    return list(_raw_in)


@app.get("/raw-logs")
def raw_logs() -> list[dict[str, Any]]:
    return list(_raw_out)
