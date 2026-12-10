"""API handler for Agent Inbox piece."""
from __future__ import annotations

from typing import Any

from core import store


def handle(action: str, payload: dict[str, Any]) -> dict[str, Any]:
    if action == "list":
        items = store.list_inbox()
        return {"items": items, "open_count": sum(1 for i in items if i.get("status") == "open")}
    if action == "add":
        return {"item": store.add_inbox_item(payload)}
    if action in ("approve", "done", "reopen", "reply"):
        item_id = str(payload.get("id") or "")
        return {"item": store.update_inbox_item(item_id, action, str(payload.get("reply") or ""))}
    raise ValueError(f"Unknown Inbox action: {action}")
