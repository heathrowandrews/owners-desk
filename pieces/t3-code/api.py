"""API handler for the T3 Code piece."""
from __future__ import annotations

from typing import Any

from core import store, t3_bridge


def handle(action: str, payload: dict[str, Any]) -> dict[str, Any]:
    if action == "status":
        return t3_bridge.detect_status(payload.get("url"))
    if action == "set-url":
        url = str(payload.get("url") or "").strip().rstrip("/")
        if not t3_bridge.is_loopback_url(url):
            raise ValueError("URL must use localhost or 127.0.0.1.")
        store.save_prefs({"t3_url": url})
        return t3_bridge.detect_status(url)
    raise ValueError(f"Unknown T3 Code action: {action}")
