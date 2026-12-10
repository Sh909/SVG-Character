"""Ellipse tool: drag the bounding box; Shift makes a circle, Ctrl draws from the center."""

from __future__ import annotations

from typing import Any

from chareditor.core.elements import Element, Ellipse
from chareditor.core.geometry.transform import Point
from chareditor.tools.base import PointerEvent
from chareditor.tools.rect_tool import drag_box
from chareditor.tools.shape_base import ShapeTool


class EllipseTool(ShapeTool):
    name = "ellipse"
    label = "Ellipse"
    shortcut = "E"

    def create_element(self) -> Element:
        return Ellipse()

    def shape_properties(self, start: Point, pos: Point, event: PointerEvent) -> dict[str, Any]:
        box = drag_box(start, pos, event)
        c = box.center
        return {"cx": c.x, "cy": c.y, "rx": box.width / 2, "ry": box.height / 2}
