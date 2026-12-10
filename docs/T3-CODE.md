# T3 Code & AI Agent Integration

Owner's Desk works as a calm visual shell around [T3 Code](https://github.com/pingdotgg/t3code) and local coding agents (Antigravity, Codex, Claude Code, and Gemini CLI).

## 1. Run T3 Code inside Owner's Desk

Start your local T3 Code server:

```bash
# Quick start with npx:
npx t3

# Or bind a dedicated loopback port:
t3 serve --host 127.0.0.1 --port 18968
```

Then open **T3 Code** on your Owner's Desk desktop:
- Owner's Desk checks your configured URL (default `http://127.0.0.1:18968`) and also scans common local ports (`18968`, `3773`, `3000`).
- Once detected, T3 Code loads inside the XP window through the local framing proxy (`/t3-proxy/`).
- All controls (`Reconnect`, `Workspace View`, `Status & Setup View`, `Options…`) stay folded in the native `File`, `View`, and `Tools` menus so the top header stays calm.

## 2. Change the T3 Code server URL

Inside the **T3 Code** window:
1. Select **Tools → Options…**.
2. Enter any local loopback URL (for example `http://127.0.0.1:3773`).
3. Select **Save & Connect**.

## 3. Send Agent Approvals to Your Taskbar

Any coding agent, Git hook, or workflow script can post a visual review card to your **Agent Inbox** with a single local HTTP request:

```bash
curl -X POST http://127.0.0.1:8780/api/inbox \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Ready to merge PR #42",
    "summary": "All 18 unit tests passed on main.",
    "source": "T3 Code",
    "kind": "review",
    "steps": [
      {"label": "Planned", "state": "done"},
      {"label": "Built", "state": "done"},
      {"label": "Tested", "state": "done"},
      {"label": "Your review", "state": "active"}
    ],
    "facts": [
      {"label": "Branch", "value": "feat/xp-theme"},
      {"label": "Tests", "value": "18 passed"}
    ]
  }'
```

Or use the included helper script:

```bash
./scripts/notify-inbox.sh "Build passed" "All checks are green." "Claude Code"
```

The taskbar Inbox badge updates automatically. Open **Agent Inbox** to approve, mark done, or leave a reply.

## 4. Private Mobile Access (Optional)

To reach your Owner's Desk and T3 Code from your phone or iPad on a private network:

```bash
tailscale serve --bg 8780
```

Owner's Desk adapts automatically below `600px` width with full-screen windows and 44pt touch controls.
