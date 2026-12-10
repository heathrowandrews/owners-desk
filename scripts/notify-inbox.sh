#!/bin/bash
# Send an approval or review card straight to your local Owner's Desk Inbox.
# Usage:
#   ./scripts/notify-inbox.sh "Ready to ship" "All tests passed." "T3 Code"
set -euo pipefail

TITLE="${1:-Agent update}"
SUMMARY="${2:-An agent sent a task for your review.}"
SOURCE="${3:-T3 Code}"
URL="${OWNERS_DESK_URL:-http://127.0.0.1:8780}"

python3 - "$TITLE" "$SUMMARY" "$SOURCE" "$URL" <<'PY'
import json, sys, urllib.request

title, summary, source, url = sys.argv[1:5]
payload = json.dumps({
    "title": title,
    "summary": summary,
    "source": source,
    "kind": "review",
}).encode("utf-8")
try:
    req = urllib.request.Request(
        f"{url.rstrip('/')}/api/inbox",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5):
        print("Card added.")
except (OSError, ValueError):
    sys.exit("Could not add the card. Check that the desk is open.")
PY
