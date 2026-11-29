"""Tab ownership — browser-harness §4.3's guards, as a
policy registry a daemon consumes (shortlist item 11).

A state file maps owner → tabs and survives daemon
restarts. Three methods are GUARDED — attach · close ·
activate may never act on another owner's tab — and
destructive operations are refused outright for shared /
parent owners, whose tabs other clients may be using.

This module decides; it does not act. It holds no browser
connection and issues no command — the daemon that
consumes it supplies the acting side.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

GUARDED_METHODS = ("attach", "close", "activate")
DESTRUCTIVE_METHODS = ("close",)
SHARED_OWNERS = ("shared", "parent")


class OwnershipError(RuntimeError):
    pass


class TabRegistry:
    def __init__(self, state_path: str | Path):
        self.path = Path(state_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._state: dict[str, list[str]] = {}
        if self.path.exists():
            self._state = json.loads(self.path.read_text())

    def _save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._state, indent=1, sort_keys=True))
        os.replace(tmp, self.path)

    def register(self, owner: str, tab_id: str) -> None:
        tabs = self._state.setdefault(owner, [])
        if tab_id not in tabs:
            tabs.append(tab_id)
            self._save()

    def owner_of(self, tab_id: str) -> str | None:
        for owner, tabs in self._state.items():
            if tab_id in tabs:
                return owner
        return None

    def release(self, owner: str, tab_id: str) -> None:
        if self.owner_of(tab_id) != owner:
            raise OwnershipError(f"{owner!r} does not own tab {tab_id!r}")
        self._state[owner].remove(tab_id)
        if not self._state[owner]:
            del self._state[owner]
        self._save()

    def authorize(self, owner: str, method: str, tab_id: str) -> bool:
        """The guard. Returns True or raises OwnershipError —
        a refusal is an exception, never a silent False the
        caller could ignore."""
        if method in DESTRUCTIVE_METHODS and owner in SHARED_OWNERS:
            raise OwnershipError(
                f"destructive method {method!r} is refused for shared/parent owner {owner!r}")
        if method in GUARDED_METHODS:
            holder = self.owner_of(tab_id)
            if holder is not None and holder != owner:
                raise OwnershipError(
                    f"{method} on tab {tab_id!r} refused — it belongs to {holder!r}, not {owner!r}")
        return True
