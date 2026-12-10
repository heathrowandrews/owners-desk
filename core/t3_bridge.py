"""Safe local bridge and framing proxy for a T3 Code workspace server.

Checks local health, validates loopback-only addresses, and runs an internal
loopback HTTP + WebSocket framing proxy so T3 Code embeds cleanly inside Owner's Desk.
"""
from __future__ import annotations

import asyncio
import http.client
import ipaddress
import re
import threading
import urllib.parse
from typing import Any

from core import store

COMMON_PORTS = (18968, 3773, 3000)
_FRAME_ANCESTORS = "frame-ancestors 'self' http://127.0.0.1:* http://localhost:*"
_MAX_HEAD = 65536
_CHUNK = 65536


def is_loopback_url(url: str) -> bool:
    try:
        if not isinstance(url, str) or any(ord(ch) < 32 for ch in url):
            return False
        parsed = urllib.parse.urlparse(url)
        if parsed.username is not None or parsed.password is not None or parsed.port == 0:
            return False
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").strip().lower()
    if host in ("localhost", "127.0.0.1", "::1"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def probe_url(url: str, timeout: float = 0.5) -> dict[str, Any]:
    if not is_loopback_url(url):
        return {"ok": False, "url": url, "status": 0, "reason": "Only local loopback URLs are allowed."}
    # Contact the selected loopback server directly. Never follow a redirect.
    parsed = urllib.parse.urlsplit(url)
    connection = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
    conn = connection(parsed.hostname, parsed.port, timeout=timeout)
    try:
        target = urllib.parse.urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
        conn.request("GET", target, headers={"User-Agent": "OwnersDesk/1.0"})
        status = conn.getresponse().status
        return {"ok": 200 <= status < 500, "url": url, "status": status, "reason": f"HTTP {status}"}
    except (OSError, ValueError, http.client.HTTPException):
        return {"ok": False, "url": url, "status": 0, "reason": "No local server found"}
    finally:
        conn.close()


def _rewrite_req_head(raw_head: bytes, upstream_host: str) -> tuple[bytes, bool, int, bool]:
    text = raw_head.decode("latin-1")
    lines = text.split("\r\n")
    req_line = lines[0] if lines else ""
    headers: list[tuple[str, str]] = []
    is_upgrade = False
    content_length = 0
    is_chunked = False
    for line in lines[1:]:
        if not line or ":" not in line:
            continue
        name, val = line.split(":", 1)
        lname = name.strip().lower()
        sval = val.strip()
        if lname == "upgrade" and sval:
            is_upgrade = True
        elif lname == "content-length":
            try:
                content_length = max(0, int(sval))
            except ValueError:
                content_length = 0
        elif lname == "transfer-encoding" and "chunked" in sval.lower():
            is_chunked = True
        headers.append((name, val))
    out = [req_line]
    for name, val in headers:
        lname = name.strip().lower()
        if lname == "host":
            out.append(f"Host: {upstream_host}")
            continue
        if not is_upgrade and lname in ("connection", "keep-alive"):
            continue
        out.append(f"{name}:{val}")
    if not is_upgrade:
        out.append("Connection: close")
    return ("\r\n".join(out) + "\r\n\r\n").encode("latin-1"), is_upgrade, content_length, is_chunked


def _rewrite_resp_head(raw_head: bytes, is_upgrade: bool = False) -> bytes:
    text = raw_head.decode("latin-1")
    lines = text.split("\r\n")
    status_line = lines[0] if lines else "HTTP/1.1 200 OK"
    out = [status_line]
    has_csp = False
    for line in lines[1:]:
        if not line or ":" not in line:
            continue
        name, val = line.split(":", 1)
        lname = name.strip().lower()
        if lname == "x-frame-options":
            continue
        if not is_upgrade and lname in ("connection", "keep-alive"):
            continue
        if lname == "content-security-policy":
            has_csp = True
            val = re.sub(r"(?i)frame-ancestors\s+[^;]+", _FRAME_ANCESTORS, val)
        out.append(f"{name}:{val}")
    if not has_csp and not is_upgrade:
        out.append(f"Content-Security-Policy: {_FRAME_ANCESTORS}")
    if not is_upgrade:
        out.append("Connection: close")
    return ("\r\n".join(out) + "\r\n\r\n").encode("latin-1")


async def _read_head(reader: asyncio.StreamReader) -> tuple[bytes, bytes]:
    buf = bytearray()
    while b"\r\n\r\n" not in buf:
        chunk = await reader.read(4096)
        if not chunk:
            return b"", b""
        buf.extend(chunk)
        if len(buf) > _MAX_HEAD:
            raise ValueError("HTTP header block too large")
    idx = buf.index(b"\r\n\r\n")
    return bytes(buf[:idx]), bytes(buf[idx + 4:])


async def _forward_exact(
    reader: asyncio.StreamReader, writer: asyncio.StreamWriter, total: int, extra: bytes
) -> None:
    rem = total
    if extra:
        take = extra[:rem]
        writer.write(take)
        await writer.drain()
        rem -= len(take)
    while rem > 0:
        data = await reader.read(min(_CHUNK, rem))
        if not data:
            break
        writer.write(data)
        await writer.drain()
        rem -= len(data)


async def _forward_chunked(
    reader: asyncio.StreamReader, writer: asyncio.StreamWriter, extra: bytes
) -> None:
    buf = bytearray(extra)

    async def read_line() -> bytes:
        while b"\r\n" not in buf:
            more = await reader.read(4096)
            if not more:
                out = bytes(buf)
                buf.clear()
                return out
            buf.extend(more)
        idx = buf.index(b"\r\n") + 2
        out = bytes(buf[:idx])
        del buf[:idx]
        return out

    async def read_exact(n: int) -> bytes:
        while len(buf) < n:
            more = await reader.read(min(_CHUNK, n - len(buf)))
            if not more:
                break
            buf.extend(more)
        out = bytes(buf[:n])
        del buf[:n]
        return out

    while True:
        size_line = await read_line()
        if not size_line:
            break
        writer.write(size_line)
        size = int(size_line.split(b";", 1)[0].strip(), 16)
        if size == 0:
            while True:
                trailer = await read_line()
                writer.write(trailer)
                if not trailer or trailer == b"\r\n":
                    break
            await writer.drain()
            break
        chunk = await read_exact(size + 2)
        writer.write(chunk)
        await writer.drain()


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, initial: bytes = b"") -> None:
    try:
        if initial:
            writer.write(initial)
            await writer.drain()
        while True:
            data = await reader.read(_CHUNK)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except (OSError, asyncio.CancelledError):
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass


class T3FramingProxy:
    """Internal loopback HTTP + WebSocket proxy for framing local T3 Code."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._port = 0
        self._upstream = "http://127.0.0.1:18968"
        self._started = threading.Event()
        self._thread: threading.Thread | None = None

    def set_upstream(self, url: str) -> int:
        if not is_loopback_url(url):
            raise ValueError("T3 Code URL must use localhost or 127.0.0.1.")
        with self._lock:
            self._upstream = url.rstrip("/")
            if self._thread is None:
                self._thread = threading.Thread(target=self._run, daemon=True)
                self._thread.start()
        self._started.wait(timeout=3.0)
        return self._port

    def _current_target(self) -> tuple[str, int, str]:
        with self._lock:
            url = self._upstream
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        return host, port, f"{host}:{port}"

    async def _handle(self, c_reader: asyncio.StreamReader, c_writer: asyncio.StreamWriter) -> None:
        u_writer: asyncio.StreamWriter | None = None
        try:
            raw_head, extra = await _read_head(c_reader)
            if not raw_head:
                c_writer.close()
                return
            host, port, host_hdr = self._current_target()
            req_head, is_upgrade, content_length, is_chunked = _rewrite_req_head(raw_head, host_hdr)
            u_reader, u_writer = await asyncio.open_connection(host, port)
            u_writer.write(req_head)
            await u_writer.drain()

            if is_upgrade:
                resp_head, u_extra = await _read_head(u_reader)
                if not resp_head:
                    c_writer.close()
                    u_writer.close()
                    return
                c_writer.write(_rewrite_resp_head(resp_head, is_upgrade=True))
                await c_writer.drain()
                await asyncio.gather(
                    _pipe(c_reader, u_writer, extra),
                    _pipe(u_reader, c_writer, u_extra),
                )
                return

            if is_chunked:
                await _forward_chunked(c_reader, u_writer, extra)
            elif content_length > 0:
                await _forward_exact(c_reader, u_writer, content_length, extra)
            elif extra:
                u_writer.write(extra)
                await u_writer.drain()

            resp_head, u_extra = await _read_head(u_reader)
            if not resp_head:
                c_writer.close()
                u_writer.close()
                return
            c_writer.write(_rewrite_resp_head(resp_head, is_upgrade=False))
            await c_writer.drain()
            await _pipe(u_reader, c_writer, u_extra)
        except Exception:
            try:
                c_writer.write(
                    b"HTTP/1.1 502 Bad Gateway\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\n"
                    b"Local T3 Code server is unreachable."
                )
                await c_writer.drain()
            except Exception:
                pass
            try:
                c_writer.close()
            except Exception:
                pass
        finally:
            if u_writer is not None:
                try:
                    u_writer.close()
                except Exception:
                    pass

    def _run(self) -> None:
        async def serve() -> None:
            server = await asyncio.start_server(self._handle, "127.0.0.1", 0)
            sock = server.sockets[0]
            self._port = sock.getsockname()[1]
            self._started.set()
            async with server:
                await server.serve_forever()

        asyncio.run(serve())


_PROXY = T3FramingProxy()


def active_upstream(custom_url: str | None = None) -> str:
    prefs = store.get_prefs()
    configured = (custom_url or prefs.get("t3_url") or "http://127.0.0.1:18968").strip().rstrip("/")
    if is_loopback_url(configured) and probe_url(configured, timeout=0.3)["ok"]:
        return configured
    for port in COMMON_PORTS:
        candidate = f"http://127.0.0.1:{port}"
        if probe_url(candidate, timeout=0.25)["ok"]:
            return candidate
    return configured


def _build_proxy_url(proxy_port: int, upstream_url: str) -> str:
    parsed = urllib.parse.urlparse(upstream_url)
    suffix = parsed.path or "/"
    if parsed.query:
        suffix = f"{suffix}?{parsed.query}"
    if parsed.fragment:
        suffix = f"{suffix}#{parsed.fragment}"
    if proxy_port:
        return f"http://127.0.0.1:{proxy_port}{suffix}"
    return f"/t3-proxy{suffix}"


def detect_status(custom_url: str | None = None) -> dict[str, Any]:
    prefs = store.get_prefs()
    configured = (custom_url or prefs.get("t3_url") or "http://127.0.0.1:18968").strip().rstrip("/")
    primary = probe_url(configured)
    if primary["ok"]:
        proxy_port = _PROXY.set_upstream(configured)
        return {
            "connected": True,
            "url": configured,
            "proxy_url": _build_proxy_url(proxy_port, configured),
            "status": primary["status"],
            "message": "Connected to local T3 Code.",
        }
    for port in COMMON_PORTS:
        candidate = f"http://127.0.0.1:{port}"
        if candidate == configured:
            continue
        check = probe_url(candidate, timeout=0.35)
        if check["ok"]:
            proxy_port = _PROXY.set_upstream(candidate)
            return {
                "connected": True,
                "url": candidate,
                "proxy_url": _build_proxy_url(proxy_port, candidate),
                "status": check["status"],
                "message": "Found local T3 Code.",
            }
    return {
        "connected": False,
        "url": configured,
        "proxy_url": "",
        "status": 0,
        "message": "T3 Code is not running on this computer yet.",
    }
