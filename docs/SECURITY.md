# Security — local-ipc

## 🎯 TL;DR

Local does not mean trusted: other users and stray processes share the machine.

## 🛡️ Rules

- **Owner-only from creation.** Directory mode 700, socket bound under umask 077 — no time-of-check/time-of-use window.
- **Token on every request.** Possession of the socket path is not enough; the mode-600 token must be presented each time.
- **Identity by ping.** The daemon reports its own pid; a client verifies it is talking to the process it expects.
- **Ownership before action.** Tab actions are authorized against the registry; the registry itself never performs actions.
