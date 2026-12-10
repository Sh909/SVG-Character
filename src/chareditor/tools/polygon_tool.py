"""Polygon / star tool (Inkscape's star tool): drag from the center to a corner.

The drag sets the radius and the direction of the first corner; Shift snaps
that direction to 15° steps. Corner count, star/polygon and inner ratio come
from ``ShapeSettings``.
"""

from __future__ import annotations

from typing import Any

from chareditor.core.elements import Element, Star
from chareditor.core.geometry.transform import Point
from chareditor.tools.base import PointerEvent
from chareditor.tools.shape_base import ShapeTool

ANGLE_SNAP_DEG = 15.0


class PolygonTool(ShapeTool):
    name = "polygon"
    label = "Polygon"
    shortcut = "*"

    def create_element(self) -> Element:
        shapes = self.session.settings.shapes
        return Star(
            corners=shapes.star_corners,
            inner_ratio=shapes.star_inner_ratio,
            is_star=shapes.star_is_star,
        )

    def shape_properties(self, start: Point, pos: Point, event: PointerEvent) -> dict[str, Any]:
        v = pos - start
        angle = v.angle()
        if event.modifiers.shift:
            angle = round(angle / ANGLE_SNAP_DEG) * ANGLE_SNAP_DEG
        return {"cx": start.x, "cy": start.y, "radius": v.length(), "angle": angle}
