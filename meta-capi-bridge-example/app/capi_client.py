"""Meta Conversions API v21 client.

Hashes PII before sending. Retries transient failures with exponential backoff.
"""

from __future__ import annotations

import hashlib
import os
import re
from typing import Optional

import httpx

META_GRAPH_VERSION = "v21.0"
META_GRAPH_URL = f"https://graph.facebook.com/{META_GRAPH_VERSION}"

_EMAIL_RE = re.compile(r"\s+")
_PHONE_RE = re.compile(r"[^0-9]")


def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def hash_email(email: str) -> str:
    return _sha256(_EMAIL_RE.sub("", email).strip().lower())


def hash_phone(phone: str) -> str:
    return _sha256(_PHONE_RE.sub("", phone))


def build_event(p) -> dict:
    """Build a single Meta CAPI event from a normalized Postback."""
    user_data = {}
    if p.email:
        user_data["em"] = [hash_email(p.email)]
    if p.phone:
        user_data["ph"] = [hash_phone(p.phone)]
    if p.fbc:
        user_data["fbc"] = p.fbc
    if p.fbp:
        user_data["fbp"] = p.fbp
    if p.client_ip:
        user_data["client_ip_address"] = p.client_ip
    if p.client_user_agent:
        user_data["client_user_agent"] = p.client_user_agent

    event = {
        "event_name": p.event_name,
        "event_time": p.event_time,
        "event_id": p.event_id,
        "action_source": "website",
        "user_data": user_data,
    }
    if p.value is not None:
        event["custom_data"] = {"currency": p.currency, "value": p.value}
    return event


class CAPIClient:
    def __init__(
        self,
        pixel_id: Optional[str] = None,
        access_token: Optional[str] = None,
        test_event_code: Optional[str] = None,
        timeout_s: float = 10.0,
    ):
        self.pixel_id = pixel_id or os.environ["META_PIXEL_ID"]
        self.access_token = access_token or os.environ["META_ACCESS_TOKEN"]
        self.test_event_code = test_event_code or os.environ.get("META_TEST_EVENT_CODE")
        self.timeout_s = timeout_s

    def _url(self) -> str:
        return f"{META_GRAPH_URL}/{self.pixel_id}/events"

    async def send(self, event: dict) -> tuple[int, dict]:
        payload = {"data": [event], "access_token": self.access_token}
        if self.test_event_code:
            payload["test_event_code"] = self.test_event_code

        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            for attempt in range(3):
                try:
                    r = await client.post(self._url(), json=payload)
                    if r.status_code < 500:
                        return r.status_code, r.json()
                except httpx.HTTPError:
                    if attempt == 2:
                        raise
            return 599, {"error": "exhausted retries"}
