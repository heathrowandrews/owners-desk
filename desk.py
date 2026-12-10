#!/usr/bin/env python3
"""Owner's Desk: a calm, Windows XP-skinned local workspace for AI agents and T3 Code.

Run with:
    python3 desk.py
"""
from __future__ import annotations

import argparse
import http.client
import ipaddress
import json
import mimetypes
import os
import platform
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

# Bytecode can contain the path of this checkout. Keep it out of the release.
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import pieces as pieces_mod
from core import demo, store, t3_bridge

VERSION = "1.0.0"
STARTED_AT = time.time()

_FAVICON_SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
    b'<rect x="2" y="3" width="28" height="26" rx="5" fill="#2868e8"/>'
    b'<path d="M2 22 Q11 14 21 20 T30 19 L30 29 H2 Z" fill="#5eb830"/>'
    b'</svg>'
)


def _is_loopback_host(host: str) -> bool:
    clean = host.strip().lower().strip("[]")
    if clean in ("localhost", "127.0.0.1", "::1"):
        return True
    try:
        return ipaddress.ip_address(clean).is_loopback
    except ValueError:
        return False


def _safe_static_path(base: Path, rel: str) -> Path | None:
    clean = urllib.parse.unquote(rel).lstrip("/")
    base_resolved = base.resolve()
    try:
        target = (base_resolved / clean).resolve()
    except (OSError, RuntimeError, ValueError):
        return None
    if target.is_relative_to(base_resolved) and target.is_file():
        return target
    return None


class DeskServer(ThreadingHTTPServer):
    demo = False
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address):
        # The standard handler prints the client address and a full traceback.
        if os.environ.get("OWNERS_DESK_VERBOSE") == "1":
            print("Request failed.", file=sys.stderr)


class OwnersDeskHandler(BaseHTTPRequestHandler):
    server: DeskServer
    server_version = f"OwnersDesk/{VERSION}"

    def log_message(self, format: str, *args: Any) -> None:
        # The standard messages include the request line and client address.
        pass

    def log_request(self, code="-", size="-") -> None:
        if os.environ.get("OWNERS_DESK_VERBOSE") == "1" and isinstance(code, int):
            print(f"HTTP {int(code)}", file=sys.stderr)

    def send_error(self, code, message=None, explain=None):
        # Protocol errors can include input supplied by the client.
        self._send_json(code, {"error": "Request failed."})

    def _send_security_headers(self, is_html: bool = False) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        if is_html:
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; "
                "style-src 'self' 'unsafe-inline'; "
                "script-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: http://127.0.0.1:* http://localhost:*; "
                "frame-src 'self' http://127.0.0.1:* http://localhost:*; "
                "connect-src 'self';",
            )

    def _check_host_and_origin(self, mutating: bool = False) -> bool:
        server_host = str(self.server.server_address[0])
        server_port = int(self.server.server_address[1])
        host_header = (self.headers.get("Host") or "").strip()
        try:
            host = urllib.parse.urlsplit("//" + host_header)
            host_port = host.port if host.port is not None else 80
            valid_host = (host.hostname and host.username is None and
                          not (host.path or host.query or host.fragment))
        except ValueError:
            valid_host = False
        if not valid_host or (_is_loopback_host(server_host) and
                              (not _is_loopback_host(host.hostname) or host_port != server_port)):
            self._send_json(403, {"error": "Blocked untrusted Host header."})
            return False

        if mutating:
            fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
            if fetch_site == "cross-site":
                self._send_json(403, {"error": "Cross-site requests are blocked."})
                return False
            origin = self.headers.get("Origin")
            if origin is not None:
                try:
                    source = urllib.parse.urlsplit(origin)
                    source_port = source.port if source.port is not None else 80
                    same_origin = (source.scheme == "http" and source.hostname == host.hostname and
                                   source_port == host_port == server_port and _is_loopback_host(source.hostname) and
                                   source.username is None and not (source.path or source.query or source.fragment))
                except ValueError:
                    same_origin = False
                if not same_origin:
                    self._send_json(403, {"error": "Cross-origin write rejected."})
                    return False
        return True

    def _send_json(self, code: int, data: Any) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, body: bytes, ctype: str, cache: str = "no-cache") -> None:
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self._send_security_headers(is_html=ctype.startswith("text/html"))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        data = path.read_bytes()
        ctype, _ = mimetypes.guess_type(str(path))
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json", "image/svg+xml"):
            ctype = f"{ctype}; charset=utf-8"
        self._send_bytes(data, ctype)

    def _read_json_body(self) -> dict[str, Any]:
        raw_len = self.headers.get("Content-Length") or "0"
        length = int(raw_len)
        if length < 0:
            raise ValueError("Invalid Content-Length.")
        if length == 0:
            return {}
        if length > 3_000_000:
            raise ValueError("Request body is too large.")
        raw = self.rfile.read(length)
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object.")
        return parsed

    def _proxy_t3(self, method: str) -> None:
        if self.server.demo:
            self._send_json(403, {"error": "The demo uses sample work only."})
            return
        upstream = t3_bridge.active_upstream()
        if not t3_bridge.is_loopback_url(upstream):
            self._send_json(400, {"error": "T3 Code URL must be a local loopback address."})
            return
        parsed = urllib.parse.urlparse(upstream)
        sub_path = self.path[len("/t3-proxy"):] or "/"
        if not sub_path.startswith("/"):
            sub_path = "/" + sub_path
        conn_cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        body = None
        length = max(0, int(self.headers.get("Content-Length") or 0))
        if length > 0:
            body = self.rfile.read(min(length, 10_000_000))
        fwd_headers = {
            k: v for k, v in self.headers.items()
            if k.lower() not in ("host", "connection", "accept-encoding", "origin")
        }
        fwd_headers["Host"] = f"{parsed.hostname}:{port}"
        try:
            conn = conn_cls(parsed.hostname or "127.0.0.1", port, timeout=4.0)
            conn.request(method, sub_path, body=body, headers=fwd_headers)
            resp = conn.getresponse()
            data = resp.read()
            self.send_response(resp.status)
            for k, v in resp.getheaders():
                lk = k.lower()
                if lk in ("x-frame-options", "content-security-policy", "transfer-encoding", "connection"):
                    continue
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            conn.close()
        except OSError:
            self._send_json(502, {"error": "T3 Code is not reachable at the configured local URL."})

    def _t3_status(self, url):
        if self.server.demo:
            return {"connected": False, "url": "", "proxy_url": "", "status": 0,
                    "message": "The demo uses sample work only."}
        return t3_bridge.detect_status(url)

    def do_GET(self) -> None:
        if not self._check_host_and_origin(mutating=False):
            return
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/t3-proxy"):
            self._proxy_t3("GET")
            return

        if path == "/favicon.ico":
            self._send_bytes(_FAVICON_SVG, "image/svg+xml; charset=utf-8", cache="max-age=86400")
            return

        if path in ("/", "/index.html"):
            self._send_file(ROOT / "station" / "index.html")
            return

        if path == "/api/health":
            self._send_json(200, {
                "ok": True,
                "app": "owners-desk",
                "version": VERSION,
                "uptime_sec": int(time.time() - STARTED_AT),
                "python": platform.python_version(),
                "platform": platform.system(),
                "demo": self.server.demo,
                "data_dir": "Temporary demo folder" if self.server.demo else store.display_data_dir(),
            })
            return

        if path == "/api/bootstrap":
            installed = pieces_mod.discover_pieces(ROOT)
            inbox = store.list_inbox()
            open_count = sum(1 for i in inbox if i.get("status") == "open")
            prefs = store.get_prefs()
            self._send_json(200, {
                "version": VERSION,
                "prefs": prefs,
                "pieces": installed,
                "inbox_open": open_count,
                "inbox_total": len(inbox),
                "demo": self.server.demo,
                "t3": self._t3_status(prefs.get("t3_url")),
                "system": {
                    "platform": platform.system(),
                    "python": platform.python_version(),
                    "uptime_sec": int(time.time() - STARTED_AT),
                },
            })
            return

        if path == "/api/pieces":
            self._send_json(200, {"pieces": pieces_mod.discover_pieces(ROOT)})
            return

        if path == "/api/prefs":
            self._send_json(200, store.get_prefs())
            return

        if path == "/api/inbox":
            items = store.list_inbox()
            self._send_json(200, {
                "items": items,
                "open_count": sum(1 for i in items if i.get("status") == "open"),
            })
            return

        if path == "/api/notes":
            self._send_json(200, {"notes": store.list_notes()})
            return

        if path == "/api/t3/status":
            qs = urllib.parse.parse_qs(parsed.query)
            custom = qs.get("url", [None])[0]
            self._send_json(200, self._t3_status(custom))
            return

        if path.startswith("/station/"):
            target = _safe_static_path(ROOT / "station", path[len("/station/"):])
            if target:
                self._send_file(target)
                return

        if path.startswith("/pieces/"):
            rel = path[len("/pieces/"):]
            if rel.endswith("/"):
                rel += "index.html"
            target = _safe_static_path(ROOT / "pieces", rel)
            if self.server.demo and target == ROOT / "pieces/t3-code/index.html":
                target = ROOT / "pieces/t3-code/demo.html"
            if target:
                self._send_file(target)
                return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if not self._check_host_and_origin(mutating=True):
            return
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/t3-proxy"):
            self._proxy_t3("POST")
            return

        try:
            body = self._read_json_body()
        except ValueError:
            self._send_json(400, {"error": "Send a valid JSON object within the size limit."})
            return

        if path == "/api/prefs":
            if "t3_url" in body and body["t3_url"]:
                if not t3_bridge.is_loopback_url(str(body["t3_url"])):
                    self._send_json(400, {"error": "T3 Code URL must use localhost or 127.0.0.1."})
                    return
            try:
                saved = store.save_prefs(body)
            except ValueError as err:
                self._send_json(400, {"error": str(err)})
                return
            self._send_json(200, saved)
            return

        if path == "/api/inbox":
            try:
                created = store.add_inbox_item(body)
            except ValueError as err:
                self._send_json(400, {"error": str(err)})
                return
            self._send_json(201, created)
            return

        if path.startswith("/api/inbox/"):
            parts = path.strip("/").split("/")
            if len(parts) == 4:
                _, _, item_id, action = parts
                try:
                    updated = store.update_inbox_item(item_id, action, str(body.get("reply") or ""))
                except KeyError as err:
                    self._send_json(404, {"error": str(err)})
                    return
                except ValueError as err:
                    self._send_json(400, {"error": str(err)})
                    return
                self._send_json(200, updated)
                return

        if path == "/api/notes":
            saved = store.save_note(body)
            self._send_json(200, saved)
            return

        if path.startswith("/api/pieces/"):
            parts = path.strip("/").split("/")
            if len(parts) == 4:
                _, _, slug, action = parts
                if self.server.demo and slug == "t3-code":
                    if action == "status":
                        self._send_json(200, self._t3_status(None))
                    else:
                        self._send_json(403, {"error": "The demo uses sample work only."})
                    return
                try:
                    result = pieces_mod.call_piece_api(ROOT, slug, action, body)
                except FileNotFoundError:
                    self._send_json(404, {"error": "Piece not found."})
                    return
                except ValueError:
                    self._send_json(400, {"error": "Check the settings and try again."})
                    return
                except Exception:
                    self._send_json(400, {"error": "Piece request failed."})
                    return
                self._send_json(200, result)
                return

        self._send_json(404, {"error": "Not found"})

    def do_DELETE(self) -> None:
        if not self._check_host_and_origin(mutating=True):
            return
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/api/notes/"):
            note_id = path.strip("/").split("/")[-1]
            if store.delete_note(note_id):
                self._send_json(200, {"deleted": note_id})
            else:
                self._send_json(404, {"error": "Note not found"})
            return
        self._send_json(404, {"error": "Not found"})


def _existing_desk_running(host: str, port: int) -> bool:
    probe_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    conn = http.client.HTTPConnection(probe_host, port, timeout=0.6)
    try:
        conn.request("GET", "/api/health")
        response = conn.getresponse()
        if response.status == 200:
            info = json.loads(response.read(4096))
            return isinstance(info, dict) and bool(info.get("ok") and info.get("app") == "owners-desk" and not info.get("demo"))
    except (OSError, ValueError, http.client.HTTPException):
        pass
    finally:
        conn.close()
    return False


def create_server(host: str = "127.0.0.1", port: int = 8780) -> DeskServer:
    return DeskServer((host, port), OwnersDeskHandler)


class DeskArguments(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Check the start options. Use --help to see them.\n")


def main(argv: list[str] | None = None) -> int:
    parser = DeskArguments(
        description="Start Owner's Desk locally in your browser."
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("OWNERS_DESK_HOST", "127.0.0.1"),
        help="Host interface to bind (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=os.environ.get("OWNERS_DESK_PORT", "8780"),
        help="Port to serve on (default: 8780).",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open a browser window automatically.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print status codes to the terminal.",
    )
    parser.add_argument("--demo", action="store_true", help="Open a fresh desk with a sample photo exhibit.")
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("port")
    if args.demo:
        with demo.workspace():
            return run(args)
    return run(args)


def run(args: argparse.Namespace) -> int:

    if args.verbose:
        os.environ["OWNERS_DESK_VERBOSE"] = "1"

    server: DeskServer | None = None
    for candidate_port in ([0] if args.port == 0 else range(args.port, min(65536, args.port + 20))):
        try:
            server = create_server(args.host, candidate_port)
            break
        except OSError:
            if not args.demo and candidate_port and _existing_desk_running(args.host, candidate_port):
                url = f"http://{args.host}:{candidate_port}"
                display_url = url if args.host in ("127.0.0.1", "localhost") else "the selected address"
                print(f"Owner's Desk v{VERSION} is already running at {display_url}")
                if not args.no_browser:
                    webbrowser.open(url)
                return 0

    if server is None:
        print(f"Could not bind a local port starting at {args.port}.", file=sys.stderr)
        return 1

    server.demo = args.demo
    actual_port = server.server_address[1]
    url = f"http://{args.host}:{actual_port}"
    display_url = url if args.host in ("127.0.0.1", "localhost") else "the selected address"
    label = " demo" if args.demo else ""
    print(f"Owner's Desk{label} v{VERSION} is running at {display_url}", flush=True)
    print("Press Ctrl+C to stop.")

    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Owner's Desk.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError):
        sys.exit("Could not start the desk. Check the data folder and start options.")
