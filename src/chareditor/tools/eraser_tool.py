"""Eraser tool (Inkscape's ``eraser-tool``).

Drag to erase with a round brush whose width is in screen pixels. In Cut
mode (the default) the brush area is cut out of the objects: filled shapes
lose that area and may split into several paths, unfilled paths are cut and
the parts under the brush removed. In Delete mode every touched object is
deleted. With a selection only the selected objects are erased.
"""

from __future__ import annotations

from chareditor.core.commands.path_cmds import erase_nodes, selected_elements
from chareditor.core.elements import Element
from chareditor.core.geometry.boolean import stroke_outline
from chareditor.core.geometry.path import PathData, ellipse_subpath, polyline
from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import N_
from chareditor.core.style import LineCap, LineJoin
from chareditor.tools.base import (
    KeyEvent,
    Overlay,
    OverlayPath,
    OverlayRegion,
    PointerEvent,
    RegionKind,
    Tool,
    ToolContext,
)

STATUS = N_("Drag to erase; with a selection only the selected objects are erased")


def brush_area(points: list[Point], width: float) -> PathData:
    """Area covered by a round brush of ``width`` dragged along ``points``."""
    if len(points) == 1 or all(p.distance_to(points[0]) < 1e-9 for p in points):
        r = width / 2
        return PathData((ellipse_subpath(points[0].x, points[0].y, r, r),))
    stroke = PathData((polyline(points),))
    return stroke_outline(stroke, width, LineCap.ROUND, LineJoin.ROUND)


class EraserTool(Tool):
    name = "eraser"
    label = "Eraser"
    shortcut = "Shift+E"
    cursor = "cross"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._points: list[Point] = []
        self._pixel_size = 1.0
        self._hover: Point | None = None

    @property
    def width(self) -> float:
        """Brush width in document units at the current zoom."""
        return self.session.settings.shapes.eraser_width * self._pixel_size

    def activate(self) -> None:
        self.ctx.set_status(STATUS)

    def press(self, event: PointerEvent) -> None:
        self._pixel_size = event.pixel_size
        self._points = [event.pos]
        self.ctx.request_redraw()

    def move(self, event: PointerEvent) -> None:
        self._pixel_size = event.pixel_size
        self._hover = event.pos
        if self._points and self._points[-1].distance_to(event.pos) >= event.pixel_size:
            self._points.append(event.pos)
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        if not self._points:
            return
        if self._points[-1] != event.pos:
            self._points.append(event.pos)
        area = brush_area(self._points, self.width)
        self._points = []
        self.erase(area)
        self.ctx.request_redraw()

    def erase(self, area: PathData) -> bool:
        """Erase ``area`` (world coordinates); True if anything changed."""
        doc = self.session.document
        selected = not self.session.selection.is_empty()
        if selected:
            candidates = selected_elements(doc, self.session.selection.ids, Element)
        else:
            candidates = [n for n in doc.walk() if isinstance(n, Element)]
        ids = [
            e.id for e in candidates if e.is_effectively_visible() and not e.is_effectively_locked()
        ]
        result = erase_nodes(doc, ids, area, cut=self.session.settings.shapes.eraser_cut)
        if result is None:
            return False
        cmd, new_ids = result
        kept = [i for i in self.session.selection.ids if doc.find(i) is not None]
        self.ctx.execute(cmd)
        if selected:
            still = [i for i in kept if doc.find(i) is not None]
            self.session.selection.set(dict.fromkeys(still + new_ids))
        return True

    def cancel(self) -> None:
        self._points = []
        self.ctx.request_redraw()

    def wants_key(self, event: KeyEvent) -> bool:
        return bool(self._points) and event.key == "Escape"

    def key_press(self, event: KeyEvent) -> bool:
        if event.key == "Escape":
            if self._points:
                self.cancel()
            else:
                self.session.selection.clear()
            return True
        return False

    def overlays(self, pixel_size: float) -> list[Overlay]:
        width = self.session.settings.shapes.eraser_width * pixel_size
        if self._points:
            return [OverlayRegion(brush_area(self._points, width), RegionKind.ERASER)]
        if self._hover is not None:
            r = width / 2
            return [OverlayPath(PathData((ellipse_subpath(self._hover.x, self._hover.y, r, r),)))]
        return []
