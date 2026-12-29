# Local IPC

Authenticated local communication between processes on one machine, plus a registry that decides which owner may act on which browser tab — the custody controls, without a daemon attached.

## 🎯 TL;DR

- **Owner-only socket.** A per-user runtime directory (mode 700) and a Unix socket bound owner-only from creation — no window where another user could connect.
- **Token on every request.** A per-daemon random token, stored mode 600, must ride on every message.
- **Identity before trust.** A ping handshake makes the daemon report its own process id before a client trusts it.
- **Tab ownership is decided, not assumed.** Attach, close, and activate may never act on another owner's tab; destructive methods are refused for shared owners.

Status: public repo, built in November 2026 and not actively developed since. It is a library: deliberately no browser discovery, no attach code, no websocket.

## 🧭 What it does and why

Any local daemon that drives a browser needs two things to be safe: a way for local clients to talk to it that other users on the machine cannot hijack, and a record of who owns which tab so one client's cleanup cannot close another's work. This repo is those two pieces, kept separate from any particular daemon so they can be reviewed on their own.

## 🏗️ How it is put together

```text
  client process                     daemon process
       |                                   |
       |  ping (who are you?)              |
       | --------------------------------> |
       |  pid + token check                |
       | <-------------------------------- |
       |  request + token                  |
       | --------------------------------> |
       |                                   |  tab action?
       |                                   v
       |                          +------------------+
       |                          |  tab registry    |
       |                          |  owner -> tabs   |
       |                          |  authorize()     |
       |                          +------------------+
```

## ▶️ Where it runs

In-process, wherever Python 3 runs on a Unix-like system. The socket and token live in the user's runtime directory; the tab registry is a state file that survives restarts. No network, no credentials beyond the local token it generates itself.

## 🧪 Worked example (synthetic)

Registering a tab and asking to act on someone else's:

```python
from local_ipc.tabs import TabRegistry

registry = TabRegistry("tabs.json")
registry.register("alice", "tab-1")
registry.owner_of("tab-1")          # -> "alice"
registry.authorize("bob", "close", "tab-1")
# raises OwnershipError: close on tab 'tab-1' refused —
# it belongs to 'alice', not 'bob'
```

The registry decides; it never acts. The caller performs the action only after authorization succeeds.

## 🗂️ Folder map

```text
local_ipc/   ipc.py (socket, token, identity) and
             tabs.py (ownership registry)
tests/       unit tests
docs/        architecture, deployment, security notes
```

## 🚀 Run and test

```bash
python -m pytest -q
```

Import `local_ipc.ipc` and `local_ipc.tabs` from your own daemon or client code.

## 📜 Version history

- **2026-11-29** — Authenticated IPC and tab ownership land with tests.
- **2026-12-16** — Documentation standardized: this README, the `docs/` guides, and core repo files.

## 📄 License

Apache-2.0 — see `LICENSE`. Copyright (c) 2026 Saurabh Seshabhattar.
