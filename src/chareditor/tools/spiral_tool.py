"""Spiral tool (Inkscape's spiral tool): drag from the center outwards.

The outer end of the spiral follows the pointer: the start angle is the drag
direction minus the turns. Shift snaps that direction to 15° steps (Inkscape
uses Ctrl; Shift is this app's angle-snap modifier). Turns, divergence and
inner radius come from ``ShapeSettings``.
"""

from __future__ import annotations

import math
from typing import Any

from chareditor.core.elements import Element, Spiral
from chareditor.core.geometry.transform import Point
from chareditor.tools.base import PointerEvent
from chareditor.tools.shape_base import ShapeTool

ANGLE_SNAP_DEG = 15.0


class SpiralTool(ShapeTool):
    name = "spiral"
    label = "Spiral"
    shortcut = "I"

    def create_element(self) -> Element:
        shapes = self.session.settings.shapes
        return Spiral(
            revolutions=shapes.spiral_revolutions,
            expansion=shapes.spiral_expansion,
            t0=shapes.spiral_t0,
        )

    def shape_properties(self, start: Point, pos: Point, event: PointerEvent) -> dict[str, Any]:
        v = pos - start
        angle = v.angle()
        if event.modifiers.shift:
            angle = round(angle / ANGLE_SNAP_DEG) * ANGLE_SNAP_DEG
        revolutions = self.session.settings.shapes.spiral_revolutions
        return {
            "cx": start.x,
            "cy": start.y,
            "radius": v.length(),
            "argument": math.radians(angle) - 2 * math.pi * revolutions,
        }
