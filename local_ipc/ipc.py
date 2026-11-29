"""Authenticated local IPC — browser-harness §4.2's threat
model, as a library (shortlist item 11).

The controls, each answering a named attack:
- The socket is bound under umask 0o077, so it is created
  owner-only with NO TOCTOU window before a chmod could
  run. (The upstream's macOS read is mode 0600; Linux gives
  the socket node 0700 — the control's substance is that no
  group/other bit is ever set, and bind() enforces exactly
  that, on either platform.)
- The runtime directory is PER-USER and mode 700: a shared
  directory would let another user unlink the socket and
  serve a fake daemon that receives every command.
- Every request carries a per-daemon random token (stored
  mode 600); the socket's permissions are the first wall,
  the token is the second.
- A client verifies the daemon's identity by ping — the
  daemon reports its own pid — before trusting the endpoint
  with anything else.

This module is transport + authentication only. It opens
no browser connection and holds no browser state; the tab
ownership guards live in tabs.py.
"""
from __future__ import annotations

import json
import os
import secrets
import socket
import struct
import time
from pathlib import Path


class IPCError(RuntimeError):
    pass


def runtime_dir(app: str) -> Path:
    """The per-user runtime directory for an app's socket."""
    base = os.environ.get("XDG_RUNTIME_DIR") or str(Path.home() / ".local-ipc")
    d = Path(base) / app
    d.mkdir(parents=True, exist_ok=True)
    if d.owner() != os.environ.get("USER") and d.stat().st_uid != os.getuid():
        raise IPCError(f"runtime dir {d} is not owned by this user — refusing a shared dir")
    os.chmod(d, 0o700)
    return d


def _send(conn: socket.socket, obj: dict) -> None:
    body = json.dumps(obj).encode()
    conn.sendall(struct.pack(">I", len(body)) + body)


def _recv(conn: socket.socket) -> dict:
    head = b""
    while len(head) < 4:
        chunk = conn.recv(4 - len(head))
        if not chunk:
            raise IPCError("connection closed")
        head += chunk
    (n,) = struct.unpack(">I", head)
    body = b""
    while len(body) < n:
        chunk = conn.recv(n - len(body))
        if not chunk:
            raise IPCError("connection closed mid-message")
        body += chunk
    return json.loads(body)


class Daemon:
    """The serving side: bind, authenticate, answer ping."""

    def __init__(self, app: str):
        self.dir = runtime_dir(app)
        self.sock_path = self.dir / "daemon.sock"
        self.token_path = self.dir / "daemon.token"
        self.token = secrets.token_hex(16)
        self._srv: socket.socket | None = None

    def bind(self) -> None:
        self.sock_path.unlink(missing_ok=True)
        old_umask = os.umask(0o077)
        try:
            srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            srv.bind(str(self.sock_path))
        finally:
            os.umask(old_umask)
        mode = self.sock_path.stat().st_mode & 0o777
        if mode & 0o077:
            srv.close()
            raise IPCError(
                f"socket mode is {oct(mode)} — group/other bits set; refusing to serve")
        self.token_path.write_text(self.token)
        os.chmod(self.token_path, 0o600)
        srv.listen(8)
        self._srv = srv

    def serve_once(self, handler, timeout: float = 5.0) -> dict:
        """Accept one connection, authenticate it, dispatch one
        message to handler(obj) -> obj, reply, and return the
        authenticated message."""
        if self._srv is None:
            raise IPCError("daemon not bound")
        self._srv.settimeout(timeout)
        conn, _ = self._srv.accept()
        with conn:
            msg = _recv(conn)
            if msg.get("token") != self.token:
                _send(conn, {"ok": False, "error": "unauthenticated"})
                raise IPCError("request carried no valid token — refused")
            if msg.get("method") == "ping":
                _send(conn, {"ok": True, "pid": os.getpid(), "ts": time.time()})
            else:
                _send(conn, handler(msg))
            return msg

    def close(self) -> None:
        if self._srv is not None:
            self._srv.close()
        self.sock_path.unlink(missing_ok=True)


def request(app: str, obj: dict, timeout: float = 5.0) -> dict:
    """The client side: read the token, connect, and — for any
    request after the first — the caller is expected to have
    verified the daemon by ping (see verify_daemon)."""
    d = runtime_dir(app)
    token = (d / "daemon.token").read_text().strip()
    msg = dict(obj)
    msg["token"] = token
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(timeout)
        conn.connect(str(d / "daemon.sock"))
        _send(conn, msg)
        return _recv(conn)


def verify_daemon(app: str) -> int:
    """Ping the daemon and return its pid — identity first,
    trust second. Raises if the endpoint does not answer as
    a daemon of this app."""
    reply = request(app, {"method": "ping"})
    if not reply.get("ok") or not isinstance(reply.get("pid"), int):
        raise IPCError("endpoint did not answer ping as a daemon")
    return reply["pid"]
