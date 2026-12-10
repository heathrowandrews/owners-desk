"""End-to-end HTTP, security, proxy, and API tests for Owner's Desk."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

import desk
from core import pieces as pieces_mod
from core import t3_bridge


class _DummyT3Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        body = b"<!doctype html><html><body>T3 Ready</body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class OwnersDeskServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old_home = os.environ.get("OWNERS_DESK_HOME")
        self._old_verbose = os.environ.get("OWNERS_DESK_VERBOSE")
        os.environ["OWNERS_DESK_HOME"] = self._tmp.name
        os.environ.pop("OWNERS_DESK_VERBOSE", None)

        self.server = desk.create_server("127.0.0.1", 0)
        self.port = self.server.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        if self._old_home is None:
            os.environ.pop("OWNERS_DESK_HOME", None)
        else:
            os.environ["OWNERS_DESK_HOME"] = self._old_home
        if self._old_verbose is None:
            os.environ.pop("OWNERS_DESK_VERBOSE", None)
        else:
            os.environ["OWNERS_DESK_VERBOSE"] = self._old_verbose
        self._tmp.cleanup()

    def _req(
        self,
        path: str,
        method: str = "GET",
        payload: dict | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> tuple[int, dict | str, dict[str, str]]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=4) as resp:
                raw = resp.read().decode("utf-8")
                hdrs = {k.lower(): v for k, v in resp.headers.items()}
                if "application/json" in resp.headers.get("Content-Type", ""):
                    return resp.status, json.loads(raw), hdrs
                return resp.status, raw, hdrs
        except urllib.error.HTTPError as err:
            with err:
                raw = err.read().decode("utf-8")
            hdrs = {k.lower(): v for k, v in err.headers.items()}
            try:
                return err.code, json.loads(raw), hdrs
            except ValueError:
                return err.code, raw, hdrs

    def test_root_favicon_and_privacy_safe_health(self) -> None:
        code, html, hdrs = self._req("/")
        self.assertEqual(code, 200)
        self.assertIn("Owner's Desk", html)
        self.assertIn('data-look="xp"', html)
        self.assertEqual(hdrs.get("x-content-type-options"), "nosniff")
        self.assertEqual(hdrs.get("x-frame-options"), "SAMEORIGIN")

        fcode, _, _ = self._req("/favicon.ico")
        self.assertEqual(fcode, 200)

        hcode, health, _ = self._req("/api/health")
        self.assertEqual(hcode, 200)
        self.assertTrue(health["ok"])
        self.assertEqual(health["app"], "owners-desk")
        self.assertNotIn("/Users/", health["data_dir"])
        self.assertNotIn("/var/", health["data_dir"])

    def test_diagnostics_keep_private_values_out(self):
        import contextlib
        import io

        marker = "sample-private-value"
        for verbose in ("0", "1"):
            with self.subTest(verbose=verbose), patch.dict(os.environ, {"OWNERS_DESK_VERBOSE": verbose}):
                buffer = io.StringIO()
                with contextlib.redirect_stderr(buffer):
                    self.assertEqual(self._req("/" + marker + "?q=" + marker)[0], 404)
                    self.assertEqual(self._req("/api/notes", "POST", {"title": marker})[0], 200)
                    self.server.handle_error(None, (marker, 0))
                self.assertNotIn(marker, buffer.getvalue())
                self.assertEqual(buffer.getvalue().splitlines(),
                                 ["HTTP 404", "HTTP 200", "Request failed."] if verbose == "1" else [])
        with patch.dict(os.environ, {"OWNERS_DESK_HOME": str(Path.home() / marker)}):
            self.assertEqual(self._req("/api/health")[1]["data_dir"], "Custom data folder")
        code, result, _ = self._req("/api/pieces/notes/" + marker, "POST", {})
        self.assertEqual(code, 400)
        self.assertNotIn(marker, result["error"])

    def test_bootstrap_and_pieces(self) -> None:
        code, data, _ = self._req("/api/bootstrap")
        self.assertEqual(code, 200)
        self.assertEqual(data["prefs"]["look"], "xp")
        slugs = {p["slug"] for p in data["pieces"]}
        self.assertTrue({"welcome", "t3-code", "inbox", "notes", "explorer", "control-panel", "system-health", "hello-world"}.issubset(slugs))

        # Every piece HTML loads with 200 OK and uses kit.css
        for p in data["pieces"]:
            pcode, phtml, _ = self._req(p["entry"])
            self.assertEqual(pcode, 200, f"Piece {p['slug']} failed to load")
            self.assertIn("/station/kit.css", phtml)

    def test_prefs_persistence_and_security_guards(self) -> None:
        code, saved, _ = self._req("/api/prefs", "POST", {"look": "paper", "owner_name": "Desk owner"})
        self.assertEqual(code, 200)
        self.assertEqual(saved["look"], "paper")
        self.assertEqual(saved["owner_name"], "Desk owner")

        # Reject remote T3 URL
        bad_code, err, _ = self._req("/api/prefs", "POST", {"t3_url": "https://example.com/evil"})
        self.assertEqual(bad_code, 400)
        self.assertIn("localhost", err["error"].lower())

        # Reject unsafe wallpaper URL / SVG XSS
        wcode, _, _ = self._req("/api/prefs", "POST", {"wallpaper_url": "javascript:alert(1)"})
        self.assertEqual(wcode, 400)
        scode, _, _ = self._req("/api/prefs", "POST", {"wallpaper_url": "data:image/svg+xml;base64,PHN2Zz4="})
        self.assertEqual(scode, 400)

        # Reject cross-origin and untrusted Host writes
        xcode, _, _ = self._req("/api/inbox", "POST", {"title": "CSRF"}, {"Origin": "https://evil.example"})
        self.assertEqual(xcode, 403)
        fcode, _, _ = self._req("/api/inbox", "POST", {"title": "CSRF"}, {"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(fcode, 403)
        hcode, _, _ = self._req("/api/health", "GET", None, {"Host": "evil.example"})
        self.assertEqual(hcode, 403)

        self.assertTrue(t3_bridge.is_loopback_url("http://127.0.0.1:18968"))
        self.assertTrue(t3_bridge.is_loopback_url("http://localhost:3773"))
        self.assertFalse(t3_bridge.is_loopback_url("https://example.com"))

    def test_writes_require_the_same_origin_and_leave_records_intact_on_refusal(self):
        path = "/api/notes"
        title = {"title": "Sample proof"}
        code, note, _ = self._req(path, "POST", title, {"Origin": self.base})
        self.assertEqual(code, 200)
        before = self._req(path)[1]
        for headers in [
            {"Origin": "null"}, {"Origin": self.base.replace("http:", "https:")},
            {"Origin": "http://localhost:" + str(self.port)}, {"Origin": "http://127.0.0.1:1"},
            {"Origin": "http://localhost:invalid"}, {"Sec-Fetch-Site": "cross-site"},
            {"Host": "example.invalid"}, {"Host": "localhost:invalid"},
        ]:
            for method in ("POST", "DELETE"):
                with self.subTest(headers=headers, method=method):
                    target = path if method == "POST" else path + "/" + note["id"]
                    code, _, _ = self._req(target, method, title if method == "POST" else None, headers)
                    self.assertEqual(code, 403)
        self.assertEqual(self._req(path)[1], before)
        self.assertEqual(self._req(path + "/" + note["id"], "DELETE", extra_headers={"Origin": self.base})[0], 200)

    def test_html_security_headers_on_shell_and_pieces(self):
        for path in ("/", "/pieces/notes/", "/pieces/inbox/index.html"):
            with self.subTest(path=path):
                code, _, headers = self._req(path)
                self.assertEqual(code, 200)
                self.assertEqual(headers["referrer-policy"], "no-referrer")
                self.assertEqual(headers["x-content-type-options"], "nosniff")
                self.assertEqual(headers["x-frame-options"], "SAMEORIGIN")
                rules = {}
                for rule in headers["content-security-policy"].split(";"):
                    if rule.strip():
                        name, *values = rule.split()
                        rules[name] = values
                self.assertEqual(rules["default-src"], ["'self'"])
                self.assertEqual(rules["connect-src"], ["'self'"])
                self.assertEqual(set(rules["script-src"]), {"'self'", "'unsafe-inline'"})
                self.assertEqual(set(rules["frame-src"]), {"'self'", "http://localhost:*", "http://127.0.0.1:*"})

    def test_static_paths_stay_in_their_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            public = root / "station"
            public.mkdir()
            (public / "sample.txt").write_text("public")
            (root / "outside.txt").write_text("outside")
            (public / "link.txt").symlink_to(root / "outside.txt")
            with patch.object(desk, "ROOT", root):
                self.assertEqual(self._req("/station/sample.txt")[:2], (200, "public"))
                for path in ("../outside.txt", "%2e%2e/outside.txt", "link.txt", "%00"):
                    with self.subTest(path=path):
                        code, body, _ = self._req("/station/" + path)
                        self.assertEqual(code, 404)
                        self.assertNotIn("outside", str(body))

    def test_demo_has_its_own_data_and_no_live_bridge(self):
        from core import demo
        self._req("/api/notes", "POST", {"title": "Owner copy"})
        before = self._req("/api/notes")[1]
        self.server.demo = True
        with patch.object(t3_bridge, "probe_url", side_effect=AssertionError("Demo contacted T3")):
            for _ in range(2):
                with demo.workspace():
                    info = self._req("/api/bootstrap")[1]
                    self.assertTrue(info["demo"])
                    self.assertEqual((info["inbox_open"], info["inbox_total"]), (2, 3))
                    self.assertFalse(info["t3"]["connected"])
                    self.assertEqual(self._req("/api/t3/status")[1]["status"], 0)
                    self.assertEqual(self._req("/api/pieces/t3-code/status", "POST", {})[1]["status"], 0)
                    self.assertEqual(self._req("/api/pieces/t3-code/set-url", "POST", {})[0], 403)
                    self.assertEqual(self._req("/t3-proxy/")[0], 403)
                    self.assertFalse(desk._existing_desk_running("127.0.0.1", self.port))
                    notes = self._req("/api/notes")[1]["notes"]
                    self.assertEqual([n["title"] for n in notes], ["East wall plan", "Packing list"])
                    self._req("/api/notes", "POST", {"title": "Demo edit"})
        self.server.demo = False
        self.assertEqual(self._req("/api/notes")[1], before)
        self.assertTrue(desk._existing_desk_running("127.0.0.1", self.port))

    def test_demo_launch_beside_a_running_desk(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "TMPDIR": tmp}
            command = [sys.executable, "-u", str(desk.ROOT / "desk.py"), "--demo", "--no-browser",
                       "--host", "127.0.0.1", "--port", str(self.port)]
            with subprocess.Popen(command, env=env, stdout=subprocess.PIPE, text=True) as child:
                try:
                    url = child.stdout.readline().strip().split()[-1]
                    self.assertNotEqual(url, self.base)
                    with urllib.request.urlopen(url + "/api/health", timeout=3) as response:
                        self.assertTrue(json.load(response)["demo"])
                    self.assertFalse(self._req("/api/health")[1]["demo"])
                finally:
                    if child.poll() is None:
                        if os.name == "nt":
                            child.terminate()
                        else:
                            child.send_signal(signal.SIGINT)
                        child.wait(timeout=5)
            if os.name != "nt":
                self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_t3_framing_proxy_strips_frame_blocks(self) -> None:
        dummy = HTTPServer(("127.0.0.1", 0), _DummyT3Handler)
        t3_port = dummy.server_address[1]
        t3_thread = threading.Thread(target=dummy.serve_forever, daemon=True)
        t3_thread.start()
        try:
            code, status, _ = self._req(f"/api/t3/status?url=http://127.0.0.1:{t3_port}/?token=demo")
            self.assertEqual(code, 200)
            self.assertTrue(status["connected"])
            proxy_url = status["proxy_url"]
            self.assertTrue(proxy_url.startswith("http://127.0.0.1:"))
            self.assertTrue(proxy_url.endswith("/?token=demo"))

            with urllib.request.urlopen(proxy_url, timeout=4) as resp:
                body = resp.read().decode("utf-8")
                self.assertEqual(resp.status, 200)
                self.assertIn("T3 Ready", body)
                self.assertIsNone(resp.headers.get("X-Frame-Options"))
                self.assertIn("127.0.0.1", resp.headers.get("Content-Security-Policy", ""))
        finally:
            dummy.shutdown()
            dummy.server_close()

    def test_inbox_lifecycle(self) -> None:
        code, created, _ = self._req("/api/inbox", "POST", {
            "title": "Check XP look",
            "summary": "Verify all edges are calm and crisp.",
            "source": "T3 Code",
        })
        self.assertEqual(code, 201)
        item_id = created["id"]

        code, updated, _ = self._req(f"/api/inbox/{item_id}/approve", "POST", {"reply": "Looks calm."})
        self.assertEqual(code, 200)
        self.assertEqual(updated["status"], "approved")
        self.assertEqual(updated["reply"], "Looks calm.")

    def test_notes_crud(self) -> None:
        code, saved, _ = self._req("/api/notes", "POST", {"title": "Test Note", "body": "Hello hill."})
        self.assertEqual(code, 200)
        note_id = saved["id"]

        code, listing, _ = self._req("/api/notes")
        self.assertEqual(code, 200)
        self.assertTrue(any(n["id"] == note_id for n in listing["notes"]))

        code, deleted, _ = self._req(f"/api/notes/{note_id}", "DELETE")
        self.assertEqual(code, 200)
        self.assertEqual(deleted["deleted"], note_id)

    def test_static_and_piece_api_traversal_blocked(self) -> None:
        code, _, _ = self._req("/station/../desk.py")
        self.assertEqual(code, 404)
        with self.assertRaises(FileNotFoundError):
            pieces_mod.call_piece_api(desk.ROOT, "../core", "test", {})


if __name__ == "__main__":
    unittest.main()
