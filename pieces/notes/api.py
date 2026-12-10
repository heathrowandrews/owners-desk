"""API handler for Notes piece."""
from __future__ import annotations

from typing import Any

from core import store


def handle(action: str, payload: dict[str, Any]) -> dict[str, Any]:
    if action == "list":
        return {"notes": store.list_notes()}
    if action == "save":
        return {"note": store.save_note(payload)}
    if action == "delete":
        ok = store.delete_note(str(payload.get("id") or ""))
        return {"deleted": ok}
    raise ValueError(f"Unknown Notes action: {action}")
