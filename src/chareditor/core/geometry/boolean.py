"""Boolean operations on ``PathData`` (union, difference, intersection, exclusion).

The work is delegated to a ``BooleanBackend`` so the engine can be replaced.
The default backend uses Skia's PathOps (``skia-pathops``), which keeps
Bézier curves in the result (Qt's ``QPainterPath`` booleans flatten them into
hundreds of line segments). Inputs are filled with the nonzero rule, like SVG.
"""

from __future__ import annotations

from collections.abc import Sequence
from enum import Enum
from typing import Protocol

import pathops

from chareditor.core.geometry.bezier import Cubic, Line, Quadratic, Segment
from chareditor.core.geometry.path import PathData, Subpath
from chareditor.core.geometry.transform import Point
from chareditor.core.style import LineCap, LineJoin


class BooleanOp(Enum):
    UNION = "union"
    DIFFERENCE = "difference"
    INTERSECTION = "intersection"
    EXCLUSION = "exclusion"


class BooleanBackend(Protocol):
    def apply(self, op: BooleanOp, a: PathData, b: PathData) -> PathData: ...


# --- Skia PathOps backend ---------------------------------------------------------

_SKIA_OPS = {
    BooleanOp.UNION: pathops.PathOp.UNION,
    BooleanOp.DIFFERENCE: pathops.PathOp.DIFFERENCE,
    BooleanOp.INTERSECTION: pathops.PathOp.INTERSECTION,
    BooleanOp.EXCLUSION: pathops.PathOp.XOR,
}


def _to_skia(data: PathData) -> pathops.Path:
    path = pathops.Path(fillType=pathops.FillType.WINDING)
    for sp in data.subpaths:
        if not sp.segments:
            continue
        path.moveTo(*sp.start)
        for seg in sp.segments:
            if isinstance(seg, Line):
                path.lineTo(*seg.p1)
            elif isinstance(seg, Quadratic):
                path.quadTo(*seg.p1, *seg.p2)
            elif isinstance(seg, Cubic):
                path.cubicTo(*seg.p1, *seg.p2, *seg.p3)
        if sp.closed:
            path.close()
    return path


def _from_skia(path: pathops.Path) -> PathData:
    subpaths: list[Subpath] = []
    start: Point | None = None
    current = Point(0.0, 0.0)
    segments: list[Segment] = []

    def flush(closed: bool) -> None:
        nonlocal start, segments
        if start is not None and segments:
            if closed and current != start:
                segments.append(Line(current, start))
            subpaths.append(Subpath(start, tuple(segments), closed))
        start, segments = None, []

    for verb, pts in path.segments:
        if verb == "qCurveTo" and pts[-1] is None:
            # A closed TrueType-style contour with no on-curve point (skia writes circles
            # like this): no moveTo before it, and it starts between its last and first points.
            offs = [Point(float(x), float(y)) for x, y in pts[:-1]]
            flush(False)
            start = current = (offs[-1] + offs[0]) * 0.5
            for k, off in enumerate(offs):
                to = (off + offs[(k + 1) % len(offs)]) * 0.5
                segments.append(Quadratic(current, off, to))
                current = to
            continue
        points = [Point(float(x), float(y)) for x, y in pts]
        if verb == "moveTo":
            flush(False)
            start = current = points[0]
        elif verb == "lineTo":
            if points[0] != current:
                segments.append(Line(current, points[0]))
                current = points[0]
        elif verb == "curveTo":
            segments.append(Cubic(current, *points))
            current = points[-1]
        elif verb == "qCurveTo":
            # TrueType-style: consecutive off-curve points imply on-curve midpoints.
            *offs, end = points
            for k, off in enumerate(offs):
                to = end if k == len(offs) - 1 else (off + offs[k + 1]) * 0.5
                segments.append(Quadratic(current, off, to))
                current = to
        elif verb == "closePath":
            flush(True)
            current = start or current
        elif verb == "endPath":
            flush(False)
    flush(False)
    return PathData(tuple(subpaths)).with_node_types(None)


class SkiaBackend:
    def apply(self, op: BooleanOp, a: PathData, b: PathData) -> PathData:
        result = pathops.op(_to_skia(a), _to_skia(b), _SKIA_OPS[op], fix_winding=True)
        return _from_skia(result)


DEFAULT_BACKEND: BooleanBackend = SkiaBackend()


# --- public API ---------------------------------------------------------------------


def boolean(
    op: BooleanOp, a: PathData, b: PathData, backend: BooleanBackend | None = None
) -> PathData:
    return (backend or DEFAULT_BACKEND).apply(op, a, b)


_SKIA_CAPS = {
    LineCap.BUTT: pathops.LineCap.BUTT_CAP,
    LineCap.ROUND: pathops.LineCap.ROUND_CAP,
    LineCap.SQUARE: pathops.LineCap.SQUARE_CAP,
}
_SKIA_JOINS = {
    LineJoin.MITER: pathops.LineJoin.MITER_JOIN,
    LineJoin.ROUND: pathops.LineJoin.ROUND_JOIN,
    LineJoin.BEVEL: pathops.LineJoin.BEVEL_JOIN,
}


def stroke_outline(
    data: PathData,
    width: float,
    cap: LineCap = LineCap.BUTT,
    join: LineJoin = LineJoin.MITER,
    miter_limit: float = 4.0,
) -> PathData:
    """Filled outline of the stroke of ``data`` (Path ▸ Stroke to Path), without
    overlaps. Skia approximates round parts with conics, turned into quadratics."""
    if width <= 0:
        return PathData()
    path = _to_skia(data)
    path.stroke(width, _SKIA_CAPS[cap], _SKIA_JOINS[join], miter_limit)
    path.convertConicsToQuads(max(width * 0.005, 1e-3))
    path.simplify(fix_winding=True)
    return _from_skia(path)


def combine(
    op: BooleanOp, operands: Sequence[PathData], backend: BooleanBackend | None = None
) -> PathData:
    """Apply ``op`` left to right over ``operands`` (bottom-most first)."""
    if not operands:
        return PathData()
    result = operands[0]
    for data in operands[1:]:
        result = boolean(op, result, data, backend)
    return result
