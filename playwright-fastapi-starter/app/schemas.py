from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, HttpUrl


class QuoteRequest(BaseModel):
    target: HttpUrl
    selector_to_wait_for: Optional[str] = Field(
        default=None, description="CSS selector to wait for before extracting."
    )
    timeout_ms: int = Field(default=20_000, ge=1_000, le=60_000)


class QuoteStatus(BaseModel):
    task_id: str
    status: Literal["queued", "running", "done", "failed"]
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None
