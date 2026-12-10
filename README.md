# Owner's Desk

A local, XP-inspired desk for agent reviews and notes.

![The desktop shows a print proof beside its hanging plan.](docs/desktop.png)

## Try the print room

From the project folder, run this command with Python 3.9 or later.

```sh
python3 desk.py --demo
```

Select **Approve** on the hill print. Open **Notes** to see the plan for the east wall.
Each demo starts with fresh sample data. T3 Code is optional.

<p><img src="docs/phone.png" width="260" alt="The phone shows the print proof with its size, paper, and Approve button."></p>

## Open your desk

Extract the project folder. You need Python 3.9 or later and a browser.
Open the launcher for your system.

| System | Open this file |
| --- | --- |
| macOS | **Start Owner's Desk.command** |
| Windows | **start.bat** |
| Linux | **Start Desk.desktop**. If your file manager asks, select **Allow Launching**. |

Your browser opens the desk. Select a tool once to open it. Keep the launcher window open while you work. Press **Ctrl+C** in that window to stop.
You can also run `python3 desk.py` from the project folder. Get Python from [python.org](https://www.python.org/downloads/).

| Tool | What you can do |
| --- | --- |
| Agent Inbox | Read a request, approve work, or send a reply to the local app. |
| Notes | Write a note and return to it later. |
| T3 Code | Open your local coding workspace in a desk window. |
| Display & Look | Choose a desk style or set a wallpaper. |

## How it works

The desk uses the Python standard library and binds to the local computer by default.
It stores your notes and settings in `~/.owners-desk/`. The server keeps no access log by default.
The MIT license covers the code and original artwork.
This project uses original CSS and icons. Microsoft has no affiliation with this project and does not endorse it.

[Connect T3 Code](docs/T3-CODE.md) · [Build a tool](docs/BUILDING_A_PIECE.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md) · [The green hill](TRIBUTE.md) · [License](LICENSE)
