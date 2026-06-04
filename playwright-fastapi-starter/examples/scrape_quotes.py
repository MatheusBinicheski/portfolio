"""Smoke-test the running service against a stable public page."""

from __future__ import annotations

import sys
import time
import urllib.request
import json

BASE = "http://localhost:8000"


def post(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        f"{BASE}{path}",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def get(path: str) -> dict:
    with urllib.request.urlopen(f"{BASE}{path}") as r:
        return json.loads(r.read())


def main() -> int:
    submit = post("/quote", {"target": "https://quotes.toscrape.com/"})
    task_id = submit["task_id"]
    print(f"submitted: {task_id}")

    deadline = time.time() + 60
    while time.time() < deadline:
        s = get(f"/quote/{task_id}")
        if s["status"] in ("done", "failed"):
            print(json.dumps(s, indent=2))
            return 0 if s["status"] == "done" else 1
        time.sleep(0.5)

    print("timed out", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
