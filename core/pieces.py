"""Modular piece discovery and API dispatch for Owner's Desk."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def discover_pieces(root: Path) -> list[dict[str, Any]]:
    pieces_dir = root / "pieces"
    if not pieces_dir.is_dir():
        return []
    found: list[dict[str, Any]] = []
    for manifest_path in sorted(pieces_dir.glob("*/piece.json")):
        try:
            meta = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(meta, dict):
            continue
        slug = str(meta.get("slug") or manifest_path.parent.name).strip()
        if not SLUG_RE.match(slug) or slug != manifest_path.parent.name:
            continue
        if not all(meta.get(k) for k in ("name", "icon", "summary")):
            continue
        found.append({
            "slug": slug,
            "name": str(meta["name"]),
            "icon": str(meta["icon"]),
            "summary": str(meta["summary"]),
            "category": str(meta.get("category", "Workspace")),
            "desktop": bool(meta.get("desktop", True)),
            "pinned": bool(meta.get("pinned", False)),
            "order": int(meta.get("order", 50)),
            "width": int(meta.get("width", 780)),
            "height": int(meta.get("height", 540)),
            "entry": f"/pieces/{slug}/index.html",
            "has_api": (manifest_path.parent / "api.py").is_file(),
        })
    found.sort(key=lambda p: (p["order"], p["name"].lower()))
    return found


def call_piece_api(root: Path, slug: str, action: str, payload: dict[str, Any]) -> dict[str, Any]:
    if not SLUG_RE.match(slug):
        raise FileNotFoundError("Piece not found.")
    pieces_root = (root / "pieces").resolve()
    api_path = (pieces_root / slug / "api.py").resolve()
    if not api_path.is_relative_to(pieces_root) or not api_path.is_file():
        raise FileNotFoundError("Piece API not found.")
    spec = importlib.util.spec_from_file_location(f"owners_desk_piece_{slug}", api_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load piece API.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    handler = getattr(module, "handle", None)
    if not callable(handler):
        raise RuntimeError("Piece API does not define handle(action, payload).")
    result = handler(action, payload)
    if not isinstance(result, dict):
        raise TypeError("Piece API must return a dictionary.")
    return result
