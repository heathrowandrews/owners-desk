"""Check the public tree, including this test and the scanner."""
import struct
import unittest
import zlib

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
