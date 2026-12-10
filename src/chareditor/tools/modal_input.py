"""Keyboard precision during G / R / S, as in Blender: type a value, lock an axis."""

from __future__ import annotations

from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import N_, tr
from chareditor.tools.base import KeyEvent

_NUMBER_KEYS = frozenset("0123456789.-")


# What the status bar calls each operation.
MODAL_NAMES = (N_("Grab"), N_("Rotate"), N_("Scale"), N_("Extrude"))
TIMELINE_KEYS = ("Left", "Right", " ")


class ModalInput:
    """What was typed since a modal move started."""

    def __init__(self) -> None:
        self.text = ""
        self.axis: str | None = None  # "x" or "y"

    def wants(self, event: KeyEvent) -> bool:
        mods = event.modifiers
        if mods.ctrl or mods.alt:
            return False
        return event.key in ("X", "Y", "Backspace") or (
            event.text in _NUMBER_KEYS and event.text != ""
        )

    def key(self, event: KeyEvent) -> bool:
        """Take a key; True if it was used."""
        if not self.wants(event):
            return False
        if event.key in ("X", "Y"):
            axis = event.key.lower()
            self.axis = None if self.axis == axis else axis  # the same key frees it
        elif event.key == "Backspace":
            self.text = self.text[:-1]
        elif event.text == "-":
            self.text = self.text[1:] if self.text.startswith("-") else "-" + self.text
        elif event.text == "." and "." in self.text:
            pass
        else:
            self.text += event.text
        return True

    def value(self) -> float | None:
        """The typed number, or None while there is none."""
        try:
            return float(self.text)
        except ValueError:
            return None

    def move(self, pointer_delta: Point) -> Point:
        """How far a move goes: the typed value along the locked axis (x if none is locked),
        else the pointer's move, along the locked axis if there is one."""
        typed = self.value()
        if typed is not None:
            return Point(0.0, typed) if self.axis == "y" else Point(typed, 0.0)
        if self.axis == "x":
            return Point(pointer_delta.x, 0.0)
        if self.axis == "y":
            return Point(0.0, pointer_delta.y)
        return pointer_delta

    def describe(self) -> str:
        """For the status bar."""
        parts = []
        if self.axis is not None:
            parts.append(tr("along {0}").format(self.axis.upper()))
        if self.text:
            parts.append(self.text)
        return " ".join(parts)


MODAL_KEYS_HELP = N_("type a value, X / Y lock the axis")
