# local-ipc

Authenticated local IPC + tab ownership, for any local
daemon that drives a browser — the custody controls
without the daemon.

- **ipc.py**: a per-user runtime directory (mode 700) ·
  an AF_UNIX socket bound under umask 077 (owner-only from
  creation, no TOCTOU window) · a per-daemon random token
  (mode 600) on every request · identity by ping (the
  daemon reports its own pid) before trust.
- **tabs.py**: the ownership registry — a state file
  mapping owner → tabs that survives restarts · attach /
  close / activate may never act on another owner's tab ·
  destructive methods are refused for shared/parent
  owners. The registry decides; it never acts.

There is deliberately no attach code here: no browser
discovery, no CDP, no websocket. If a future commission
takes the daemon under its named conditions, it consumes
this library — the daemon does not arrive inside it.
