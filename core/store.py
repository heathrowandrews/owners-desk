"""Local JSON state store for Owner's Desk.

Stores all user data outside the repository in ~/.owners-desk/ (or OWNERS_DESK_HOME).
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import time
import urllib.parse
import uuid
from pathlib import Path
from typing import Any

VALID_LOOKS = {"xp", "quiet", "paper", "studio", "slate", "dark", "95", "mac", "aqua"}
_DATA_IMAGE_RE = re.compile(r"^data:image/(png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/=]+$", re.I)

DEFAULT_PREFS: dict[str, Any] = {
    "look": "xp",
    "owner_name": "Owner",
    "autohide_taskbar": False,
    "wallpaper_url": "",
    "show_welcome": True,
    "t3_url": "http://127.0.0.1:18968",
    "desktop_positions": {},
}

SAMPLE_INBOX: list[dict[str, Any]] = [
    {
        "id": "demo-welcome",
        "title": "Welcome to Owner's Desk",
        "summary": "Your calm desktop is ready. Any AI agent can send a review card here with POST /api/inbox.",
        "source": "Owner's Desk",
        "kind": "review",
        "status": "open",
        "steps": [
            {"label": "Started", "state": "done"},
            {"label": "Opened", "state": "done"},
            {"label": "Your turn", "state": "active"},
        ],
        "facts": [
            {"label": "Look", "value": "Windows XP"},
            {"label": "Storage", "value": "Local JSON"},
            {"label": "API", "value": "POST /api/inbox"},
        ],
        "created_at": 0,
        "reply": "",
    },
    {
        "id": "demo-t3-connect",
        "title": "Connect T3 Code to your desktop",
        "summary": "Open the T3 Code icon on your desktop to run a local T3 Code server in a calm XP window.",
        "source": "T3 Code",
        "kind": "ask",
        "status": "open",
        "steps": [
            {"label": "Install T3", "state": "done"},
            {"label": "Run local", "state": "active"},
            {"label": "Code", "state": "todo"},
        ],
        "facts": [
            {"label": "Default URL", "value": "http://127.0.0.1:18968"},
            {"label": "Header", "value": "Native menus only"},
        ],
        "created_at": 0,
        "reply": "",
    },
]

SAMPLE_NOTES: list[dict[str, Any]] = [
    {
        "id": "calm-workspace",
        "title": "Why seeing the edges brings calm",
        "body": (
            "# Why seeing the edges brings calm\n\n"
            "Modern apps hide your tools behind endless tabs and nested menus.\n\n"
            "When you can see all the edges of your desktop, your mind stays calm. "
            "Each open window sits on the taskbar. Each app stays in one known place. "
            "Nothing steals your focus.\n\n"
            "The green hill is a tribute to the early desktop."
        ),
        "updated_at": 0,
    },
    {
        "id": "first-piece",
        "title": "Build your first piece",
        "body": (
            "# Build your first piece\n\n"
            "1. Copy `pieces/hello-world/` to `pieces/my-tool/`.\n"
            "2. Edit `piece.json` with a name and icon.\n"
            "3. Refresh Owner's Desk. Your new icon shows on the desktop.\n"
        ),
        "updated_at": 0,
    },
]


def data_dir() -> Path:
    custom = os.environ.get("OWNERS_DESK_HOME", "").strip()
    root = Path(custom).expanduser() if custom else Path.home() / ".owners-desk"
    root.mkdir(parents=True, exist_ok=True)
    return root


def display_data_dir() -> str:
    """Give diagnostics a label without revealing any user folder names."""
    if os.environ.get("OWNERS_DESK_HOME", "").strip():
        return "Custom data folder"
    return "~/.owners-desk"


def _read_json(path: Path, default: Any) -> Any:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if type(data) is type(default) else default
    except (OSError, ValueError, TypeError):
        return default


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def sanitize_wallpaper_url(raw: str) -> str:
    val = str(raw or "").strip()
    if not val:
        return ""
    if any(ch in val for ch in ('"', "'", "(", ")", "\\", "\r", "\n")):
        raise ValueError("Wallpaper path contains unsupported characters.")
    if val.startswith("/") and not val.startswith("//"):
        return val[:512]
    if val.lower().startswith("data:"):
        if len(val) > 2_500_000 or not _DATA_IMAGE_RE.match(val):
            raise ValueError("Wallpaper data image must be PNG, JPEG, WebP, or GIF under 2 MB.")
        return val
    try:
        parsed = urllib.parse.urlparse(val)
    except ValueError as err:
        raise ValueError("Wallpaper URL is not valid.") from err
    host = (parsed.hostname or "").strip().lower()
    is_local = host in ("localhost", "127.0.0.1", "::1")
    if not is_local:
        try:
            is_local = ipaddress.ip_address(host).is_loopback
        except ValueError:
            is_local = False
    if parsed.scheme in ("http", "https") and is_local:
        return val[:512]
    raise ValueError("Wallpaper must be a local image file, data image, or loopback URL.")


def get_prefs() -> dict[str, Any]:
    path = data_dir() / "prefs.json"
    saved = _read_json(path, {})
    merged = dict(DEFAULT_PREFS)
    merged.update(saved)
    return merged


def save_prefs(patch: dict[str, Any]) -> dict[str, Any]:
    current = get_prefs()
    for key, value in patch.items():
        if key not in DEFAULT_PREFS:
            continue
        if key == "look":
            look = str(value or "xp").strip().lower()
            if look not in VALID_LOOKS:
                raise ValueError("Unknown Look selected.")
            current[key] = look
        elif key == "owner_name":
            clean = re.sub(r"[\x00-\x1f\x7f]", "", str(value or "")).strip()[:40]
            current[key] = clean or "Owner"
        elif key == "autohide_taskbar" or key == "show_welcome":
            current[key] = bool(value)
        elif key == "wallpaper_url":
            current[key] = sanitize_wallpaper_url(str(value or ""))
        elif key == "t3_url":
            current[key] = str(value or "http://127.0.0.1:18968").strip().rstrip("/")
        elif key == "desktop_positions" and isinstance(value, dict):
            current[key] = value
    _write_json(data_dir() / "prefs.json", current)
    return current


def list_inbox() -> list[dict[str, Any]]:
    path = data_dir() / "inbox.json"
    if not path.exists():
        now = int(time.time())
        seeded = [dict(item, created_at=now) for item in SAMPLE_INBOX]
        _write_json(path, seeded)
        return seeded
    return _read_json(path, [])


def add_inbox_item(payload: dict[str, Any]) -> dict[str, Any]:
    items = list_inbox()
    title = str(payload.get("title", "")).strip()[:120]
    if not title:
        raise ValueError("Title is required.")

    raw_steps = payload.get("steps")
    steps: list[dict[str, str]] = []
    if isinstance(raw_steps, list):
        for s in raw_steps[:8]:
            if isinstance(s, dict) and s.get("label"):
                st = str(s.get("state") or "todo").strip().lower()
                steps.append({
                    "label": str(s["label"]).strip()[:40],
                    "state": st if st in ("done", "active", "todo") else "todo",
                })
    if not steps:
        steps = [
            {"label": "Sent", "state": "done"},
            {"label": "Your turn", "state": "active"},
        ]

    raw_facts = payload.get("facts")
    facts: list[dict[str, str]] = []
    if isinstance(raw_facts, list):
        for f in raw_facts[:12]:
            if isinstance(f, dict) and f.get("label"):
                facts.append({
                    "label": str(f["label"]).strip()[:40],
                    "value": str(f.get("value") or "").strip()[:120],
                })

    raw_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(payload.get("id") or ""))[:48]
    item = {
        "id": raw_id or f"item-{uuid.uuid4().hex[:8]}",
        "title": title,
        "summary": str(payload.get("summary", "")).strip()[:600],
        "source": str(payload.get("source", "Agent")).strip()[:60] or "Agent",
        "kind": str(payload.get("kind", "ask")).strip()[:24] or "ask",
        "status": "open",
        "steps": steps,
        "facts": facts,
        "created_at": int(time.time()),
        "reply": "",
    }
    items.insert(0, item)
    _write_json(data_dir() / "inbox.json", items)
    return item


def update_inbox_item(item_id: str, action: str, reply: str = "") -> dict[str, Any]:
    if action not in ("approve", "done", "archive", "reopen", "reply"):
        raise ValueError("Unsupported Inbox action.")
    items = list_inbox()
    for item in items:
        if item.get("id") == item_id:
            if action in ("approve", "done", "archive"):
                item["status"] = "approved" if action == "approve" else "done"
            elif action == "reopen":
                item["status"] = "open"
            elif action == "reply":
                item["status"] = "answered"
            if reply:
                item["reply"] = reply[:600]
            item["updated_at"] = int(time.time())
            _write_json(data_dir() / "inbox.json", items)
            return item
    raise KeyError("Inbox item not found.")


def list_notes() -> list[dict[str, Any]]:
    path = data_dir() / "notes.json"
    if not path.exists():
        now = int(time.time())
        seeded = [dict(n, updated_at=now) for n in SAMPLE_NOTES]
        _write_json(path, seeded)
        return seeded
    return _read_json(path, [])


def save_note(payload: dict[str, Any]) -> dict[str, Any]:
    notes = list_notes()
    raw_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(payload.get("id") or ""))[:48]
    note_id = raw_id or f"note-{uuid.uuid4().hex[:8]}"
    title = str(payload.get("title") or "Untitled note").strip()[:120]
    body = str(payload.get("body") or "")[:262_144]
    now = int(time.time())
    for note in notes:
        if note.get("id") == note_id:
            note["title"] = title
            note["body"] = body
            note["updated_at"] = now
            _write_json(data_dir() / "notes.json", notes)
            return note
    created = {"id": note_id, "title": title, "body": body, "updated_at": now}
    notes.insert(0, created)
    _write_json(data_dir() / "notes.json", notes)
    return created


def delete_note(note_id: str) -> bool:
    notes = list_notes()
    kept = [n for n in notes if n.get("id") != note_id]
    if len(kept) == len(notes):
        return False
    _write_json(data_dir() / "notes.json", kept)
    return True
