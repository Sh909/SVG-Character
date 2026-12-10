"""Minimal Qt-free observer used by the core model.

The UI adapts these to Qt signals; the future MCP server and CLI can listen
without importing Qt.
"""

from __future__ import annotations

from collections.abc import Callable


class Signal[T]:
    def __init__(self) -> None:
        self._slots: list[Callable[[T], None]] = []

    def connect(self, slot: Callable[[T], None]) -> None:
        self._slots.append(slot)

    def disconnect(self, slot: Callable[[T], None]) -> None:
        self._slots.remove(slot)

    def emit(self, value: T) -> None:
        for slot in list(self._slots):
            slot(value)
