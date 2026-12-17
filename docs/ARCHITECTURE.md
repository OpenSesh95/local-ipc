# Architecture — local-ipc

## 🎯 TL;DR

Two independent pieces: an authenticated local socket, and a tab-ownership registry. Neither knows about browsers beyond tab identifiers.

## 🧩 Parts

- **`ipc.py`** — runtime directory (mode 700), Unix socket bound under a restrictive umask so it is owner-only from creation, a per-daemon random token (mode 600) checked on every request, and a ping handshake where the daemon reports its own pid.
- **`tabs.py`** — a state file mapping owner → tabs, surviving restarts. `authorize()` refuses cross-owner attach/close/activate and destructive methods for shared or parent owners.

## 🔁 Flow

Client pings → daemon identifies itself → client sends token-bearing requests → any tab action is authorized against the registry first.
