"""Rectangle tool: drag a box; Shift makes a square, Ctrl draws from the center."""

from __future__ import annotations

from typing import Any

from chareditor.core.elements import Element, Rect
from chareditor.core.geometry.transform import BBox, Point
from chareditor.tools.base import PointerEvent
from chareditor.tools.shape_base import ShapeTool


def drag_box(start: Point, pos: Point, event: PointerEvent) -> BBox:
    """Box spanned by a drag, honouring Shift (square) and Ctrl (from center)."""
    dx = pos.x - start.x
    dy = pos.y - start.y
    if event.modifiers.shift:
        side = max(abs(dx), abs(dy))
        dx = side if dx >= 0 else -side
        dy = side if dy >= 0 else -side
    end = Point(start.x + dx, start.y + dy)
    if event.modifiers.ctrl:
        return BBox.from_points([Point(start.x - dx, start.y - dy), end])
    return BBox.from_points([start, end])


class RectTool(ShapeTool):
    name = "rect"
    label = "Rectangle"
    shortcut = "R"

    def create_element(self) -> Element:
        shapes = self.session.settings.shapes
        return Rect(rx=shapes.rect_rx, ry=shapes.rect_ry)

    def shape_properties(self, start: Point, pos: Point, event: PointerEvent) -> dict[str, Any]:
        box = drag_box(start, pos, event)
        return {"x": box.x, "y": box.y, "width": box.width, "height": box.height}
