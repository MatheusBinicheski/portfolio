"""Pydantic models for postback payloads.

Most checkout providers send a JSON body with at least:
- an event identifier (we accept several name variants)
- the user's email and/or phone
- the transaction value and currency
- the Meta click ID (fbc) and browser ID (fbp), if captured at checkout init
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, model_validator


class Postback(BaseModel):
    """Normalized incoming postback.

    Accepts the union of field names used by Hotmart, Kiwify, ClickBank, Greenn
    and Stripe webhook adapters. The model_validator below maps aliases to the
    canonical fields before validation.
    """

    event_id: str = Field(min_length=8, description="Shared id between Pixel and CAPI.")
    event_name: str = Field(default="Purchase")
    event_time: int = Field(description="Unix timestamp (seconds).")
    value: Optional[float] = None
    currency: str = Field(default="USD", min_length=3, max_length=3)
    email: Optional[str] = None
    phone: Optional[str] = None
    fbc: Optional[str] = None
    fbp: Optional[str] = None
    client_ip: Optional[str] = None
    client_user_agent: Optional[str] = None
    source: Optional[str] = Field(default=None, description="Provider that emitted the postback.")

    @model_validator(mode="before")
    @classmethod
    def _accept_aliases(cls, data: dict) -> dict:
        if not isinstance(data, dict):
            return data
        aliases = {
            "event_id": ("transaction_id", "purchase_id", "order_id", "id"),
            "event_time": ("timestamp", "created_at", "purchase_date_unix"),
            "value": ("amount", "total", "price"),
            "currency": ("currency_code", "iso_currency"),
            "email": ("buyer_email", "customer_email"),
            "phone": ("buyer_phone", "customer_phone"),
        }
        for canonical, alts in aliases.items():
            if canonical not in data:
                for alt in alts:
                    if alt in data:
                        data[canonical] = data[alt]
                        break
        return data
