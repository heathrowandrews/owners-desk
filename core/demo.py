"""Start a photo exhibit in a fresh demo folder."""
from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

from core import store


@contextmanager
def workspace():
    with tempfile.TemporaryDirectory(prefix="owners-desk-demo-") as folder:
        previous = os.environ.get("OWNERS_DESK_HOME")
        os.environ["OWNERS_DESK_HOME"] = folder
        try:
            # Start with empty lists so the regular first-run cards stay on the regular desk.
            for name in ("inbox", "notes"):
                (Path(folder) / f"{name}.json").write_text("[]\n", encoding="utf-8")
            store.save_prefs({"owner_name": "Hilltop print room (demo)"})
            setup_exhibit()
            yield
        finally:
            if previous is None:
                os.environ.pop("OWNERS_DESK_HOME", None)
            else:
                os.environ["OWNERS_DESK_HOME"] = previous


def setup_exhibit() -> None:
    packed = store.add_inbox_item({
        "title": "Pack the frames", "source": "Frame shop", "kind": "task",
        "summary": "Six oak frames are ready for the gallery wall.",
    })
    store.update_inbox_item(packed["id"], "done")
    store.add_inbox_item({
        "title": "Check the wall labels", "source": "Gallery", "kind": "review",
        "summary": "Check the print titles against the hanging plan in Notes.",
        "facts": [{"label": "Labels", "value": "6"}, {"label": "Wall", "value": "East"}],
    })
    store.add_inbox_item({
        "title": "Approve the hill print", "source": "Print room", "kind": "proof",
        "summary": "The proof is ready. Approve the print for the east wall.",
        "steps": [{"label": "Proof", "state": "done"}, {"label": "Review", "state": "active"},
                  {"label": "Print", "state": "todo"}],
        "facts": [{"label": "Paper", "value": "Warm white"}, {"label": "Size", "value": "30 × 40 cm"},
                  {"label": "Copies", "value": "6"}],
    })
    store.save_note({"title": "Packing list", "body": "6 oak frames\n6 paper labels\n1 roll of hanging tape"})
    store.save_note({
        "title": "East wall plan",
        "body": "Hilltop photo exhibit\n\nTop row: First light, Green hill, Ridge path.\n\nBottom row: Long grass, Oak shade, Last light.",
    })
