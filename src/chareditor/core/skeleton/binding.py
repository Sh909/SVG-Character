"""Bindings of drawing pieces (elements or groups) to bones.

A rigid binding needs no stored offset: the art stays in the bind pose and a
posed piece is drawn with ``delta @ world``, where ``delta`` is the bone's
posed world transform times the inverse of its bind world transform. That is
the piece's transform relative to the bone at rest, applied to the posed bone,
and it never goes stale when the piece or the bone is edited at rest.

A smooth binding bends the outline with several bones instead (``skinning.py``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

RIGID = "rigid"
SMOOTH = "smooth"


@dataclass(frozen=True, slots=True)
class Binding:
    node_id: str
    bone_id: str
    kind: str = RIGID
    # Smooth: the bones that bend it (empty: every bone of the skeleton). ``bone_id``
    # is then only where the Bones panel lists it.
    bones: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"node": self.node_id, "bone": self.bone_id, "kind": self.kind}
        if self.bones:
            data["bones"] = list(self.bones)
        return data

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Binding:
        return Binding(
            str(data["node"]),
            str(data["bone"]),
            str(data.get("kind", RIGID)),
            tuple(str(b) for b in data.get("bones", ())),
        )
