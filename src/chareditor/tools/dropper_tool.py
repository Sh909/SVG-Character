"""Dropper tool (Inkscape's dropper): pick the visible color under the pointer.

Click sets the fill of the selection (or of new objects when nothing is
selected), Shift+click sets the stroke; dragging averages the colors inside a
circle; Alt picks the inverse color.
"""

from __future__ import annotations

from chareditor.core.geometry.path import PathData, ellipse_subpath
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.i18n import N_, tr
from chareditor.core.selection_style import set_selection_style
from chareditor.core.style import Color
from chareditor.render.sample import average_visible_color
from chareditor.tools.base import (
    DRAG_TOLERANCE_PX,
    KeyEvent,
    Overlay,
    OverlayPath,
    PointerEvent,
    Tool,
    ToolContext,
)

STATUS = N_(
    "Click to set fill, Shift+click to set stroke; drag to average color in area; "
    "with Alt to pick inverse color"
)


class DropperTool(Tool):
    name = "dropper"
    label = "Dropper"
    shortcut = "D"
    cursor = "dropper"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self._center: Point | None = None
        self._radius = 0.0

    def activate(self) -> None:
        self.ctx.set_status(STATUS)

    def press(self, event: PointerEvent) -> None:
        self._center = event.pos
        self._radius = 0.0

    def move(self, event: PointerEvent) -> None:
        if self._center is None:
            return
        distance = self._center.distance_to(event.pos)
        self._radius = distance if distance > DRAG_TOLERANCE_PX * event.pixel_size else 0.0
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        if self._center is None:
            return
        color = self.pick(self._center, self._radius, event.pixel_size)
        if event.modifiers.alt:
            color = Color(255 - color.r, 255 - color.g, 255 - color.b)
        target = "stroke" if event.modifiers.shift else "fill"
        set_selection_style(self.session, label=tr("Set picked color"), **{target: color})
        self.ctx.set_status(
            tr("Picked #{0:02x}{1:02x}{2:02x} as {3}").format(color.r, color.g, color.b, target)
        )
        self.cancel()

    def pick(self, center: Point, radius: float, pixel_size: float) -> Color:
        """Visible color at ``center`` (one screen pixel) or averaged over ``radius``."""
        r = radius if radius > 0 else pixel_size / 2
        box = BBox(center.x - r, center.y - r, 2 * r, 2 * r)
        return average_visible_color(self.session.document, box, pixel_size)

    def cancel(self) -> None:
        self._center = None
        self._radius = 0.0
        self.ctx.request_redraw()

    def key_press(self, event: KeyEvent) -> bool:
        if event.key == "Escape":
            self.cancel()
            self.session.selection.clear()
            return True
        return False

    def overlays(self, pixel_size: float) -> list[Overlay]:
        if self._center is None or self._radius <= 0:
            return []
        c, r = self._center, self._radius
        return [OverlayPath(PathData((ellipse_subpath(c.x, c.y, r, r),)))]
