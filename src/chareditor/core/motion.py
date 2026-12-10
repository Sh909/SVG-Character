"""Motion generators: a wave, a float, a pulse or a sway, worked out instead of keyed by hand.

Every motion is a sine over a whole number of cycles, so it comes back to where it started and
loops with no jump. On a mesh it says how far each point moves at a moment of the animation,
from where the point rests on the page; on a bone, what offset the bone takes.

The direction is an angle on the page: 0 is right, 90 is down. Where a motion depends on where a
point is, that is measured across the direction, from 0 to 1, with 0 a quarter turn clockwise
from it: moving down, 0 is the left side and 1 the right; moving right, 0 is the bottom and 1 the
top.

- ``wave``: crests travel from 0 to 1 across the points. With ``pinned`` the side at 0 stays still
  and the movement grows from it, like a flag on its pole.
- ``float``: everything moves together.
- ``sway``: the side at 0 stays still and the movement grows faster and faster from it, so the
  shape curves like grass instead of leaning like a plank.
- ``pulse``: everything moves away from the centre and back. The direction does not count.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import tr
from chareditor.core.skeleton import BoneTransform

MOTION_KINDS = ("wave", "float", "pulse", "sway")
BONE_MOTION_KINDS = ("float", "pulse", "sway")
MAX_CYCLES = 100


class MotionError(ValueError):
    """The motion cannot be made (message for the user)."""


@dataclass(frozen=True, slots=True)
class Motion:
    kind: str = "wave"
    amplitude: float = 10.0  # page units; degrees for a bone's sway; percent for a bone's pulse
    cycles: int = 1  # how many times it repeats in the range of frames
    waves: float = 1.0  # wave: how many waves fit across the points
    angle: float = 90.0  # degrees on the page
    pinned: bool = False  # wave: the side at 0 stays still

    def __post_init__(self) -> None:
        if self.kind not in MOTION_KINDS:
            raise MotionError(tr("The motion must be one of {0}").format(", ".join(MOTION_KINDS)))
        if not 1 <= self.cycles <= MAX_CYCLES:
            raise MotionError(tr("The cycles must be from 1 to {0}").format(MAX_CYCLES))

    def direction(self) -> Point:
        radians = math.radians(self.angle)
        return Point(math.cos(radians), math.sin(radians))

    def sine(self, phase: float, shift: float = 0.0) -> float:
        return math.sin(2.0 * math.pi * (self.cycles * phase - shift))


def _across(motion: Motion, points: Sequence[Point]) -> list[float]:
    """Where each point is across the direction, from 0 to 1."""
    d = motion.direction()
    spots = [p.x * d.y - p.y * d.x for p in points]
    low, high = min(spots), max(spots)
    size = high - low
    return [(s - low) / size if size > 1e-9 else 0.0 for s in spots]


def mesh_moves(motion: Motion, points: Sequence[Point], phase: float) -> list[Point]:
    """How far each of ``points`` (where they rest on the page) moves on the page at ``phase``,
    from 0 at the start of the range to 1 at its end."""
    if not points:
        return []
    amount = motion.amplitude
    if motion.kind == "pulse":
        cx = sum(p.x for p in points) / len(points)
        cy = sum(p.y for p in points) / len(points)
        reach = max(math.hypot(p.x - cx, p.y - cy) for p in points) or 1.0
        factor = amount * motion.sine(phase) / reach
        return [Point((p.x - cx) * factor, (p.y - cy) * factor) for p in points]
    d = motion.direction()
    if motion.kind == "float":
        value = amount * motion.sine(phase)
        return [Point(d.x * value, d.y * value)] * len(points)
    result = []
    for s in _across(motion, points):
        if motion.kind == "sway":
            value = amount * s * s * motion.sine(phase)
        else:
            value = amount * motion.sine(phase, motion.waves * s)
            if motion.pinned:
                value *= s
        result.append(Point(d.x * value, d.y * value))
    return result


def bone_move(motion: Motion, phase: float) -> tuple[Point, BoneTransform]:
    """What a bone does at ``phase``: its move on the page, and the rest of its offset."""
    if motion.kind not in BONE_MOTION_KINDS:
        raise MotionError(
            tr("A bone can {0}, not {1}").format(", ".join(BONE_MOTION_KINDS), motion.kind)
        )
    value = motion.amplitude * motion.sine(phase)
    if motion.kind == "float":
        d = motion.direction()
        return Point(d.x * value, d.y * value), BoneTransform()
    if motion.kind == "sway":
        return Point(0.0, 0.0), BoneTransform(rotation=value)
    scale = max(0.01, 1.0 + value / 100.0)
    return Point(0.0, 0.0), BoneTransform(scale_x=scale, scale_y=scale)
