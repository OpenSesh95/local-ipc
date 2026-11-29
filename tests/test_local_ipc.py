"""Proofs for local-ipc (shortlist item 11)."""
import os
import stat
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from local_ipc.ipc import Daemon, IPCError, request, verify_daemon
from local_ipc.tabs import OwnershipError, TabRegistry


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    return "testapp"


def test_socket_is_owner_only_and_ping_verifies_identity(app):
    d = Daemon(app)
    d.bind()
    try:
        mode = d.sock_path.stat().st_mode & 0o777
        assert mode & 0o077 == 0  # owner-only: 0600 (macOS) or 0700 (Linux)
        assert d.token_path.stat().st_mode & 0o777 == 0o600
        t = threading.Thread(target=lambda: d.serve_once(lambda m: {"ok": True}), daemon=True)
        t.start()
        pid = verify_daemon(app)
        assert pid == os.getpid()  # the daemon IS this process here
        t.join(timeout=5)
    finally:
        d.close()


def test_wrong_token_is_refused(app):
    d = Daemon(app)
    d.bind()
    try:
        def serve():
            with pytest.raises(IPCError):
                d.serve_once(lambda m: {"ok": True})
        t = threading.Thread(target=serve, daemon=True)
        t.start()
        # forge a request with a bad token by hand
        import json as j, socket as s, struct
        from local_ipc.ipc import runtime_dir
        body = j.dumps({"method": "work", "token": "forged"}).encode()
        with s.socket(s.AF_UNIX, s.SOCK_STREAM) as conn:
            conn.connect(str(runtime_dir(app) / "daemon.sock"))
            conn.sendall(struct.pack(">I", len(body)) + body)
            head = conn.recv(4)
            (n,) = struct.unpack(">I", head)
            reply = j.loads(conn.recv(n))
        assert reply["ok"] is False
        t.join(timeout=5)
    finally:
        d.close()


def test_tab_guards(tmp_path):
    reg = TabRegistry(tmp_path / "tabs.json")
    reg.register("agent-a", "tab-1")
    reg.register("agent-b", "tab-2")
    assert reg.authorize("agent-a", "attach", "tab-1") is True
    with pytest.raises(OwnershipError):
        reg.authorize("agent-a", "close", "tab-2")       # another owner's tab
    with pytest.raises(OwnershipError):
        reg.authorize("shared", "close", "tab-1")        # destructive, shared owner
    assert reg.authorize("agent-a", "read", "tab-2") is True  # unguarded method
    # state survives a restart (a new registry over the same file)
    reg2 = TabRegistry(tmp_path / "tabs.json")
    assert reg2.owner_of("tab-2") == "agent-b"
    with pytest.raises(OwnershipError):
        reg2.release("agent-a", "tab-2")


def test_no_attach_surface_exists():
    import local_ipc.ipc as ipc_mod, local_ipc.tabs as tabs_mod
    for mod in (ipc_mod, tabs_mod):
        src = Path(mod.__file__).read_text().lower()
        for banned in ("cdp", "websocket", "devtoolsactiveport", "chrom", "playwright"):
            assert banned not in src, (mod.__name__, banned)
