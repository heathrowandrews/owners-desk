"""Check the public tree, including this test and the scanner."""
import shutil
import struct
import subprocess
import tempfile
import unittest
import zlib
from pathlib import Path

from scripts import check_privacy as check


class PublicHygieneTests(unittest.TestCase):
    def test_release_files(self):
        self.assertEqual(check.working_files(check.ROOT, check.private_terms()), [])

    def test_names_paths_and_logs(self):
        for data in ["/" + "home/" + "sample-user", "C:" + "\\Users\\" + "sample-user",
                     "desk" + ".local", "192." + "168.2.3", "sample" + "@example.org",
                     "555-" + "010-0000", "ghp_" + "x" * 24, "sample alias"]:
            with self.subTest():
                self.assertTrue(check.check_file("file", data.encode(), ["sample alias"]))
        self.assertTrue(check.check_file("sample alias.md", b"", ["sample alias"]))
        for name in [".env", "server.log", "state.db", "capture.har", ".owners-desk/data"]:
            self.assertTrue(check.check_file(name, b"", []))

    def test_nested_git_data_is_not_part_of_a_release(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".git").mkdir()
            self.assertEqual(check.working_files(root, []), [])
            (root / "other" / ".git").mkdir(parents=True)
            self.assertTrue(check.working_files(root, []))

    @unittest.skipUnless(shutil.which("git"), "The history check needs Git.")
    def test_history_needs_a_full_clone_of_this_project(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            project = root / "project"
            project.mkdir()
            self.assertIn("root", check.history(project, [])[0])
            # A shallow boundary must stop the check before it reads any commits.
            (root / ".git" / "shallow").write_text("1" * 40 + "\n")
            self.assertIn("full clone", check.history(root, [])[0])

    def test_pictures_hide_no_extra_data(self):
        original = (check.ROOT / "docs/desktop.png").read_bytes()
        self.assertTrue(check.clean_png(original))
        kind = b"tEXt"
        data = b"Comment\x00example"
        chunk = struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
        self.assertFalse(check.clean_png(original[:-12] + chunk + original[-12:]))
        self.assertFalse(check.clean_png(original + b"extra"))

    def test_required_files(self):
        for rel in ["LICENSE", "README.md", "TRIBUTE.md", "CONTRIBUTING.md", "SECURITY.md",
                    "Start Owner's Desk.command", "Start Desk.desktop", "start.sh", "start.bat",
                    "desk.py", "docs/desktop.png", "docs/phone.png"]:
            self.assertTrue((check.ROOT / rel).is_file(), rel)
