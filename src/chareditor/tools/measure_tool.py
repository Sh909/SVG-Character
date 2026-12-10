"""Measure tool (Inkscape's measure tool): drag to measure distances and angles.

Shows the total length at the middle of the line, the angle near the start
(counterclockwise from the horizontal, as in Inkscape) and every crossing with
visible objects, labelling the length of each piece between crossings. The
measurement stays on screen until the next drag or Esc. Points snap like the
other tools; Shift snaps the angle to 15° steps.
"""

from __future__ import annotations

import itertools
import math

from PySide6.QtCore import QPointF

from chareditor.core.elements import Element
from chareditor.core.geometry.transform import Point
from chareditor.core.i18n import tr
from chareditor.render.qt_path import world_path
from chareditor.tools.base import (
    KeyEvent,
    Overlay,
    OverlayLabel,
    OverlayLine,
    OverlaySnap,
    OverlayTick,
    PointerEvent,
    Tool,
    ToolContext,
)
from chareditor.tools.snapping import Snapper, SnapResult

ANGLE_SNAP_DEG = 15.0
LABEL_OFFSET_PX = 30.0


def _segment_intersection(p: Point, q: Point, a: QPointF, b: QPointF) -> float | None:
    """Parameter along p→q where it crosses segment a→b, or None."""
    rx, ry = q.x - p.x, q.y - p.y
    sx, sy = b.x() - a.x(), b.y() - a.y()
    denom = rx * sy - ry * sx
    if abs(denom) < 1e-12:
        return None
    ax, ay = a.x() - p.x, a.y() - p.y
    t = (ax * sy - ay * sx) / denom
    u = (ax * ry - ay * rx) / denom
    return t if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0 else None


class MeasureTool(Tool):
    name = "measure"
    label = "Measure"
    shortcut = "M"
    cursor = "cross"

    def __init__(self, ctx: ToolContext) -> None:
        super().__init__(ctx)
        self.start: Point | None = None
        self.end: Point | None = None
        self._dragging = False
        self._snapper: Snapper | None = None
        self._snap: SnapResult | None = None

    # --- measurement -------------------------------------------------------

    def length(self) -> float:
        if self.start is None or self.end is None:
            return 0.0
        return self.start.distance_to(self.end)

    def angle(self) -> float:
        """Degrees counterclockwise from the positive x axis (screen y points down)."""
        if self.start is None or self.end is None:
            return 0.0
        # "+ 0.0" turns -0.0 into 0.0 so a horizontal line reads "0.00°".
        return -math.degrees(math.atan2(self.end.y - self.start.y, self.end.x - self.start.x)) + 0.0

    def crossings(self) -> list[float]:
        """Sorted line parameters (0..1) where the line crosses visible objects."""
        if self.start is None or self.end is None or self.length() < 1e-9:
            return []
        p, q = self.start, self.end
        result: set[float] = set()
        for node in self.session.document.walk():
            if not isinstance(node, Element) or not node.visible:
                continue
            for polygon in world_path(node).toSubpathPolygons():
                points = list(polygon)
                for a, b in itertools.pairwise(points):
                    t = _segment_intersection(p, q, a, b)
                    if t is not None:
                        result.add(round(t, 9))
        return sorted(result)

    # --- events ------------------------------------------------------------

    def press(self, event: PointerEvent) -> None:
        self._snapper = Snapper(self.session)
        self.start = self.end = self._snapped(event.pos, event)
        self._dragging = True

    def move(self, event: PointerEvent) -> None:
        if not self._dragging or self.start is None:
            return
        pos = self._snapped(event.pos, event)
        if event.modifiers.shift:
            v = pos - self.start
            a = round(math.degrees(math.atan2(v.y, v.x)) / ANGLE_SNAP_DEG) * ANGLE_SNAP_DEG
            r = v.length()
            pos = Point(self.start.x + r * math.cos(math.radians(a)),
                        self.start.y + r * math.sin(math.radians(a)))  # fmt: skip
        self.end = pos
        self.ctx.set_status(
            tr("Length: {0:.2f} px, angle: {1:.2f}°").format(self.length(), self.angle())
        )
        self.ctx.request_redraw()

    def release(self, event: PointerEvent) -> None:
        self._dragging = False
        self._snapper = None
        self._snap = None
        self.ctx.request_redraw()

    def cancel(self) -> None:
        self.start = self.end = None
        self._dragging = False
        self._snapper = None
        self._snap = None
        self.ctx.request_redraw()

    def key_press(self, event: KeyEvent) -> bool:
        if event.key == "Escape":
            self.cancel()
            return True
        return False

    def _snapped(self, pos: Point, event: PointerEvent) -> Point:
        self._snap = self._snapper.snap_point(pos, event.pixel_size) if self._snapper else None
        return self._snap.point if self._snap is not None else pos

    # --- feedback ----------------------------------------------------------

    def overlays(self, pixel_size: float) -> list[Overlay]:
        if self.start is None or self.end is None or self.length() < 1e-9:
            return []
        p, q = self.start, self.end
        d = q - p
        length = self.length()
        normal = Point(-d.y / length, d.x / length)
        result: list[Overlay] = [OverlayLine(p, q)]
        points = [0.0, *self.crossings(), 1.0]
        for t in points[1:-1]:
            result.append(OverlayTick(p + d * t))
        if len(points) > 2:
            for t0, t1 in itertools.pairwise(points):
                if (t1 - t0) * length / pixel_size < 30:
                    continue  # too short on screen to label
                mid = p + d * ((t0 + t1) / 2) + normal * (LABEL_OFFSET_PX * pixel_size * 0.6)
                result.append(OverlayLabel(mid, f"{(t1 - t0) * length:.2f}", secondary=True))
        # Total past the end point, angle before the start point (as in Inkscape).
        offset = (d * (1 / length)) * (LABEL_OFFSET_PX * 1.5 * pixel_size)
        result.append(OverlayLabel(q + offset, f"{length:.2f} px"))
        result.append(OverlayLabel(p - offset, f"{self.angle():.2f}°"))
        if self._snap is not None:
            result.append(OverlaySnap(self._snap.point, self._snap.kind.value))
        return result
