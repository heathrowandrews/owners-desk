# Owner's Desk

Review requests and write notes side by side on a local, XP-style desktop.

[60-second Mac setup](#mac-quick-start) · [Phone view](docs/phone.png)

![The Inbox shows the hill print beside the east wall plan in Notes.](docs/desktop.png)

## Mac quick start

You need Git, [Python 3.9 or later](https://www.python.org/downloads/macos/) and a browser.
The demo needs no extra packages or account. T3 Code is optional.

Open Terminal in an empty folder.
Replace `REPO_URL` with the clone URL or the path to a local repository.
Run these commands together.

```sh
git clone -- "REPO_URL" desk &&
cd desk &&
python3 -B -m unittest discover \
  -s tests &&
python3 desk.py --demo --port 0
```

The tests check the app and scan the project files for private data.
When you see **OK**, the demo opens on a free local port.
If the browser stays closed, open the address in Terminal.

1. In **Agent Inbox**, select **Approve** for the hill print. The open count drops from **2** to **1**.
2. Select **Open Notes** to see **East wall plan**.
3. Press **Control+C** in Terminal to stop. Each demo starts with fresh sample data.

<details>
<summary>Setup help</summary>

| Problem | Action |
| --- | --- |
| No Git | Run `xcode-select --install`. Wait for the tools to install. |
| No `python3` | Try `python3.14 --version` or `python3.13 --version`. Replace `python3` on both lines with the name that works. |
| Existing copy | Open Terminal in the project folder. Run the two Python commands. |

</details>

<details>
<summary>See the print proof on a phone</summary>
<p><img src="docs/phone.png" width="260" alt="The phone shows the paper, print size and Approve button."></p>
</details>

## Keep your work

Run `python3 desk.py` or open the launcher for your system.
The desk saves your notes and settings in `~/.owners-desk/`.
Keep the Terminal window open while you work.

| System | Launcher |
| --- | --- |
| macOS | **Start Owner's Desk.command** |
| Windows | **start.bat** |
| Linux | **Start Desk.desktop**. If your file manager asks, select **Allow Launching**. |

The desk uses the Python standard library. By default, it listens only on your computer and keeps no access log.
You can [connect T3 Code](docs/T3-CODE.md) or [build a tool](docs/BUILDING_A_PIECE.md).

[Contribute](CONTRIBUTING.md) · [Check a release](SECURITY.md#check-a-release) · [The green hill](TRIBUTE.md) · [MIT license](LICENSE)

The MIT license covers the code and original artwork. The CSS and icons are original.
Microsoft has no affiliation with this project and does not endorse it.
