"""Bones and their local transforms.

A bone's local transform places its origin relative to its parent's origin,
in the parent's space (a child created at its parent's tip sits at
``(parent.length, 0)``); the bone points along its local +x axis. Scale is
part of the model for later animation features and stays 1 for now.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from chareditor.core.geometry.transform import Point, Transform
from chareditor.core.ids import new_id
from chareditor.core.style import Color

DEFAULT_BONE_COLOR = Color(0, 122, 255)  # theme accent
DEFAULT_BONE_LENGTH = 50.0


@dataclass(frozen=True, slots=True)
class BoneTransform:
    x: float = 0.0
    y: float = 0.0
    rotation: float = 0.0  # degrees, clockwise on screen (SVG y-down)
    scale_x: float = 1.0
    scale_y: float = 1.0

    def matrix(self) -> Transform:
        return (
            Transform.translate(self.x, self.y)
            @ Transform.rotate(self.rotation)
            @ Transform.scale(self.scale_x, self.scale_y)
        )

    @staticmethod
    def from_matrix(t: Transform) -> BoneTransform:
        """Closest bone transform (skew is dropped)."""
        d = t.decompose()
        return BoneTransform(d.translate_x, d.translate_y, d.rotation, d.scale_x, d.scale_y)

    def to_list(self) -> list[float]:
        return [self.x, self.y, self.rotation, self.scale_x, self.scale_y]

    @staticmethod
    def from_list(values: list[Any]) -> BoneTransform:
        return BoneTransform(*(float(v) for v in values[:5]))


# A BoneTransform used as an offset from the bind pose: nothing added,
# scale times one.
REST_OFFSET = BoneTransform()


def apply_offset(bind: BoneTransform, offset: BoneTransform) -> BoneTransform:
    """Local transform of a bone posed ``offset`` away from its ``bind``."""
    return BoneTransform(
        bind.x + offset.x,
        bind.y + offset.y,
        bind.rotation + offset.rotation,
        bind.scale_x * offset.scale_x,
        bind.scale_y * offset.scale_y,
    )


def offset_from(bind: BoneTransform, local: BoneTransform) -> BoneTransform:
    """Offset that takes ``bind`` to ``local`` (inverse of ``apply_offset``)."""

    def ratio(a: float, b: float) -> float:
        return a / b if abs(b) > 1e-12 else 1.0

    return BoneTransform(
        local.x - bind.x,
        local.y - bind.y,
        local.rotation - bind.rotation,
        ratio(local.scale_x, bind.scale_x),
        ratio(local.scale_y, bind.scale_y),
    )


@dataclass(frozen=True, slots=True)
class Bone:
    """A bone; ``bind`` is its rest (bind pose) transform relative to its parent."""

    id: str = field(default_factory=lambda: new_id("bone"))
    name: str = ""
    parent: str | None = None
    length: float = DEFAULT_BONE_LENGTH
    color: Color = DEFAULT_BONE_COLOR
    bind: BoneTransform = BoneTransform()

    def tip(self, world: Transform) -> Point:
        """End point of the bone given its world transform."""
        return world.map((self.length, 0.0))

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "parent": self.parent,
            "length": self.length,
            "color": self.color.to_hex(True),
            "bind": self.bind.to_list(),
        }

    @staticmethod
    def from_dict(data: dict[str, Any]) -> Bone:
        return Bone(
            id=str(data["id"]),
            name=str(data.get("name", "")),
            parent=data.get("parent"),
            length=float(data.get("length", DEFAULT_BONE_LENGTH)),
            color=Color.from_hex(data["color"]) if "color" in data else DEFAULT_BONE_COLOR,
            bind=BoneTransform.from_list(data.get("bind", [0, 0, 0, 1, 1])),
        )
