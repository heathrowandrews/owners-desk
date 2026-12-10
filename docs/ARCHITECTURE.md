# Architecture Overview

Owner's Desk stays intentionally small, readable, and dependency-free.

```text
owners-desk/
├── desk.py                 # HTTP server, static router, JSON API, loopback T3 proxy
├── core/
│   ├── pieces.py           # Auto-discovers pieces/*/piece.json and loads optional api.py
│   ├── store.py            # Local JSON persistence in ~/.owners-desk/
│   └── t3_bridge.py        # Loopback-only T3 Code health detection
├── station/
│   ├── index.html          # Window manager, taskbar, Start menu, Spotlight, tray
│   ├── desk.css            # Base desktop shell layout + mobile breakpoint (600px)
│   ├── looks.css           # 8 Looks (Windows XP default, Quiet, Paper, Studio, Slate, 95, Mac, Aqua)
│   ├── kit.css             # Shared window UI tokens, menus, tiles, flows, tables, dialogs
│   ├── kit.js              # DeskKit helper + cross-frame Look sync via postMessage
│   └── icons.js            # Original MIT-licensed XP-style SVG icons
├── pieces/                 # Self-contained modular apps (one folder per app)
└── tests/                  # Unit tests + automated public-hygiene leak scanner
```

## How windows stay decoupled

1. Each Piece runs inside its own `<iframe>` managed by `station/index.html`.
2. When you switch Looks in **Display & Look**, the shell updates `html[data-look]` and broadcasts `{ desk: "look", look }` to every open Piece via `postMessage`.
3. Pieces never touch each other's files. They communicate only through standard HTTP endpoints (`/api/inbox`, `/api/prefs`, `/api/notes`, `/api/pieces/<slug>/<action>`).
4. All mutable user data lives outside the repository in `~/.owners-desk/`.
