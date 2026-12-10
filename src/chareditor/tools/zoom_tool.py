"""Zoom tool (Inkscape's zoom tool).

Click zooms in by √2 around the pointer, Shift+click or right click
(``context_click``) zooms out,
dragging a rectangle zooms to that area. Esc cancels the rectangle (or
deselects when there is none).
"""

from __future__ import annotations

import math

from chareditor.core.geometry.transform import BBox, Point
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    KeyEvent,
    Overlay,
    OverlayRubberBand,
    PointerEvent,
    Tool,
    ToolContext,
)

ZOOM_STEP = math.sqrt(2)


class ZoomTool(Tool):
    name = "zoom"
    label = "Zoom"
    shortcut = "Z"
    cursor = "zoom"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._start: Point | None = None
        self._current: Point | None = None
        self._dragging = False

    def press(self, event: PointerEvent) -> None:
        self._start = self._current = event.pos
        self._dragging = False

    def context_click(self, event: PointerEvent) -> None:
        self.ctx.zoom_at(event.pos, 1 / ZOOM_STEP)

    def move(self, event: PointerEvent) -> None:
        if self._start is None:
            return
        self._current = event.pos
        if self._start.distance_to(event.pos) > DRAG_TOLERANCE_PX * event.pixel_size:
            self._dragging = True
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        if self._start is None:
            return
        if self._dragging and not event.modifiers.shift:
            self.ctx.zoom_to(BBox.from_points([self._start, event.pos]))
        else:
            factor = 1 / ZOOM_STEP if event.modifiers.shift else ZOOM_STEP
            self.ctx.zoom_at(event.pos, factor)
        self.cancel()

    def cancel(self) -> None:
        self._start = self._current = None
        self._dragging = False
        self.ctx.request_redraw()

    def key_press(self, event: KeyEvent) -> bool:
        if event.key != "Escape":
            return False
        if self._start is not None:
            self.cancel()
        else:
            self.session.selection.clear()
        return True

    def overlays(self, pixel_size: float) -> list[Overlay]:
        if self._dragging and self._start is not None and self._current is not None:
            return [OverlayRubberBand(BBox.from_points([self._start, self._current]))]
        return []
