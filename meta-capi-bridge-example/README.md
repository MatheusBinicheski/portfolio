# meta-capi-bridge-example

A clean-room reference implementation of the **postback → Meta Conversions API** bridge pattern I've shipped to production. This is **not** a copy of any client code — it's the architecture, distilled and reimplemented so anyone can use it.

## What problem this solves

When you run paid ads on Meta (Facebook/Instagram) and your conversions happen off-platform (checkout pages on Hotmart, Kiwify, Greenn, ClickBank, Stripe, etc.), you have two ways to send conversion events back to Meta:

1. **Browser-side Pixel** — easy, but blocked by ad-blockers and Safari ITP, and you lose the conversion when the user closes the tab after paying.
2. **Conversions API (CAPI)** — server-side, reliable, but requires deduplication with the Pixel events, fbc/fbp matching, and careful PII hashing.

The right answer is to use **both** and deduplicate them using a shared `event_id`. This service is the server-side half.

## Architecture

```
┌──────────────────┐         ┌─────────────────────┐         ┌──────────────────┐
│  Checkout / SaaS │ POST →  │  meta-capi-bridge   │ POST →  │  Meta CAPI v21   │
│  (postback URL)  │         │   (this service)    │         │  /events         │
└──────────────────┘         └─────────────────────┘         └──────────────────┘
                                      │
                                      ▼
                              ┌───────────────┐
                              │ event_id dedup│
                              │ (in-memory or │
                              │  Redis/SQLite)│
                              └───────────────┘
```

## Key design choices

- **`event_id` is the dedup key.** It's generated client-side at checkout-init and passed both to the Pixel and to the postback. Meta uses it to merge browser+server events.
- **`fbc` and `fbp` are captured at checkout-init**, stored in the order, and forwarded by the postback. Without them, Meta can't attribute the conversion to a click.
- **PII is SHA-256 hashed** before sending (email, phone). Never send raw PII to Meta.
- **Replay-safe:** if the same postback fires twice (network glitch, retry storm), the dedup layer drops the duplicate. Meta also dedupes via `event_id`, but we don't want to spam them.
- **Observable:** `/raw` and `/raw-logs` endpoints expose the last N incoming postbacks for debugging without a database round-trip.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/postback` | Receive a postback from your checkout provider, normalize, dedup, forward to Meta. |
| `GET` | `/raw` | Last 50 incoming postbacks (debug). |
| `GET` | `/raw-logs` | Last 50 outgoing Meta CAPI calls and their responses. |
| `GET` | `/healthz` | Healthcheck for the orchestrator. |

## What's in this folder

```
app/
  main.py           # FastAPI app, routing, healthcheck
  capi_client.py    # Meta CAPI v21 client (httpx, PII hashing)
  dedup.py          # event_id dedup with TTL
  schemas.py        # Pydantic models for postback payloads
tests/
  test_dedup.py
  test_capi_payload.py
.env.example
pyproject.toml
```

## Why this is hard in production

The naïve version of this service works on a happy path. The production version has to survive:

- Two postbacks arriving in the same 50ms window (race on the dedup check).
- A 4-hour Meta outage during which postbacks pile up — the dedup TTL has to outlast the retry window.
- Checkout providers sending the same payload schema with subtly different field names.
- Test traffic from your own QA mixed with real traffic — `/healthz` lets the LB route around the noise.

The code here addresses each of those.

## Status

This is a **reference implementation**. It's structurally identical to the bridge I run in production, but every line is freshly written for this repo. No client data, no production secrets, no client-specific integrations.
