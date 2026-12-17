# Deployment — local-ipc

## 🎯 TL;DR

A library, not a service. Nothing to deploy: imported by the daemon and client processes it connects; Python 3 standard library only. Runtime files live in the per-user runtime directory; the registry state file path is chosen by the caller. No configuration environment variables; the standard `XDG_RUNTIME_DIR` is honored when present.
