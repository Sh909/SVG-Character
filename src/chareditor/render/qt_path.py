"""Conversion of core geometry to Qt types (QPainterPath, QTransform, QColor)."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QTransform

from chareditor.core.elements import Element
from chareditor.core.geometry.bezier import Cubic, Line, Quadratic, Segment
from chareditor.core.geometry.path import PathData, Subpath
from chareditor.core.geometry.transform import BBox, Point, Transform
from chareditor.core.style import Color


def to_qtransform(t: Transform) -> QTransform:
    return QTransform(t.a, t.b, t.c, t.d, t.e, t.f)


def from_qtransform(q: QTransform) -> Transform:
    return Transform(q.m11(), q.m12(), q.m21(), q.m22(), q.dx(), q.dy())


def to_qcolor(c: Color) -> QColor:
    return QColor(c.r, c.g, c.b, c.a)


def from_qcolor(q: QColor) -> Color:
    return Color(q.red(), q.green(), q.blue(), q.alpha())


def to_bbox(r: QRectF) -> BBox:
    return BBox(r.x(), r.y(), r.width(), r.height())


def to_qpainter_path(data: PathData) -> QPainterPath:
    path = QPainterPath()
    # SVG's default fill rule is nonzero (Qt defaults to even-odd).
    path.setFillRule(Qt.FillRule.WindingFill)
    for sp in data.subpaths:
        path.moveTo(sp.start.x, sp.start.y)
        segments = sp.segments
        if sp.closed and segments and isinstance(segments[-1], Line):
            segments = segments[:-1]  # closeSubpath draws it
        for seg in segments:
            if isinstance(seg, Line):
                path.lineTo(seg.p1.x, seg.p1.y)
            elif isinstance(seg, Quadratic):
                path.quadTo(seg.p1.x, seg.p1.y, seg.p2.x, seg.p2.y)
            elif isinstance(seg, Cubic):
                path.cubicTo(seg.p1.x, seg.p1.y, seg.p2.x, seg.p2.y, seg.p3.x, seg.p3.y)
        if sp.closed:
            path.closeSubpath()
    return path


def from_qpainter_path(path: QPainterPath, close_all: bool = False) -> PathData:
    """``PathData`` for a Qt path. Contours that end at their start are closed;
    ``close_all`` closes the others too (glyph outlines are always closed)."""
    subpaths: list[Subpath] = []
    start: Point | None = None
    segments: list[Segment] = []

    def flush() -> None:
        if start is None or not segments:
            return
        end = segments[-1].end
        closed = close_all or end.distance_to(start) < 1e-9
        if closed and end.distance_to(start) >= 1e-9:
            segments.append(Line(end, start))
        elif closed and end != start:
            segments.append(_ending_at(segments.pop(), start))
        subpaths.append(Subpath(start, tuple(segments), closed).with_inferred_types())

    Type = QPainterPath.ElementType
    i, count = 0, path.elementCount()
    while i < count:
        e = path.elementAt(i)
        p = Point(e.x, e.y)
        if e.type == Type.MoveToElement:
            flush()
            start, segments = p, []
        elif e.type == Type.LineToElement:
            current = segments[-1].end if segments else start
            assert current is not None
            if p != current:
                segments.append(Line(current, p))
        elif e.type == Type.CurveToElement:
            current = segments[-1].end if segments else start
            assert current is not None
            c2, end = path.elementAt(i + 1), path.elementAt(i + 2)
            segments.append(Cubic(current, p, Point(c2.x, c2.y), Point(end.x, end.y)))
            i += 2
        i += 1
    flush()
    return PathData(tuple(subpaths))


def _ending_at(seg: Segment, end: Point) -> Segment:
    """``seg`` with its end point snapped to ``end`` (removes rounding gaps)."""
    points = list(seg.points())
    points[-1] = end
    return type(seg)(*points)


def element_path(element: Element) -> QPainterPath:
    """Outline of ``element`` as shown at rest, in its local coordinates."""
    return to_qpainter_path(element.shown_outline())


def world_path(element: Element) -> QPainterPath:
    """Outline of ``element`` in document coordinates."""
    return to_qtransform(element.world_transform()).map(element_path(element))
