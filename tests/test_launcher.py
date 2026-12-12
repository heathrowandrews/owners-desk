"""Start the desk from a launcher with an empty test profile."""
import argparse
import json
import os
from pathlib import Path
import queue
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.request

import desk


class LauncherTests(unittest.TestCase):
    def test_platform_launcher(self):
        if os.name == "nt":
            command = ["cmd", "/d", "/c", str(desk.ROOT / "start.bat")]
        else:
            name = "Start Owner's Desk.command" if sys.platform == "darwin" else "start.sh"
            launcher = desk.ROOT / name
            command = [str(launcher)] if os.access(launcher, os.X_OK) else ["/bin/sh", str(launcher)]
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, "OWNERS_DESK_HOME": folder}
            proc = subprocess.Popen([*command, "--no-browser", "--port", "0"], cwd=folder, env=env,
                                    stdout=subprocess.PIPE, text=True,
                                    start_new_session=os.name != "nt",
                                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0)
            try:
                # Use a timeout even if a broken launcher never prints its URL.
                seen = queue.Queue()
                threading.Thread(target=lambda: seen.put(proc.stdout.readline()), daemon=True).start()
                url = seen.get(timeout=15).strip().split()[-1]
                self.assertTrue(url.startswith("http://127.0.0.1:"))
                with urllib.request.urlopen(url + "/api/health", timeout=4) as response:
                    self.assertTrue(json.load(response)["ok"])
                port = url.rsplit(":", 1)[1]
                again = subprocess.run([*command, "--no-browser", "--port", port], cwd=folder, env=env,
                                       capture_output=True, text=True, timeout=10)
                self.assertEqual(again.returncode, 0)
                self.assertIn("already running at " + url, again.stdout)
            finally:
                if proc.poll() is None:
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
                    else:
                        os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=10)
                proc.stdout.close()

    @unittest.skipIf(os.name == "nt", "The shell launcher runs on Mac and Linux.")
    def test_versioned_python_from_a_folder_with_spaces(self):
        with tempfile.TemporaryDirectory(prefix="print room ") as folder:
            local = Path(folder)
            (local / "dirname").symlink_to(shutil.which("dirname"))
            for name in ("python3.13", "python3.14"):
                with self.subTest(name=name), tempfile.TemporaryDirectory() as tools:
                    (Path(tools) / name).symlink_to(sys.executable)
                    env = {**os.environ, "PATH": os.pathsep.join([folder, tools])}
                    out = subprocess.check_output(
                        ["/bin/sh", str(desk.ROOT / "start.sh"), "--help"],
                        cwd=folder, env=env, text=True, timeout=10)
                    self.assertIn("--demo", out)

    @unittest.skipIf(os.name == "nt", "The Mac launcher uses the shell.")
    def test_mac_launcher_runs_an_extracted_script(self):
        launcher = desk.ROOT / "Start Owner's Desk.command"
        with tempfile.TemporaryDirectory(prefix="print room ") as folder:
            local = Path(folder)
            (local / launcher.name).write_bytes(launcher.read_bytes())
            script = local / "start.sh"
            script.write_text('echo "Start $1"\n')
            self.assertFalse(os.access(script, os.X_OK))
            out = subprocess.check_output(["/bin/sh", str(local / launcher.name), "--demo"], text=True)
            self.assertEqual(out.strip(), "Start --demo")

    @unittest.skipIf(os.name == "nt", "Linux desktop entry uses the POSIX launcher.")
    def test_desktop_entry_handles_a_folder_with_spaces(self):
        entry = desk.ROOT / "Start Desk.desktop"
        command = shlex.split(next(row[5:] for row in entry.read_text().splitlines() if row.startswith("Exec=")))
        self.assertEqual(command[-1], "%k")
        with tempfile.TemporaryDirectory(prefix="desk launch ") as folder:
            local = Path(folder)
            (local / "start.sh").write_text("echo 'Found the launcher'\n")
            for value in (str(local / entry.name), (local / entry.name).as_uri()):
                out = subprocess.check_output([sys.executable, *command[1:-1], value], text=True)
                self.assertEqual(out.strip(), "Found the launcher")

    def test_second_click_reuses_desk_after_busy_port(self):
        args = argparse.Namespace(host="127.0.0.1", port=8780, demo=False, no_browser=False, verbose=False)
        with patch("builtins.print"), patch.object(desk, "create_server", side_effect=OSError), \
                patch.object(desk, "_existing_desk_running", side_effect=[False, True]), \
                patch.object(desk.webbrowser, "open") as browser:
            self.assertEqual(desk.run(args), 0)
            browser.assert_called_once_with("http://127.0.0.1:8781")
