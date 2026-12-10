"""Path model: subpaths made of Bézier segments, with a type per node.

A ``Subpath`` is a start point plus a chain of segments (each one starts where
the previous ends). Nodes are the segment end points:

- open subpath: ``len(segments) + 1`` nodes;
- closed subpath: the last segment ends at ``start`` (the closing segment is
  explicit, a ``Line`` when the SVG data relied on ``Z``), so there are
  ``len(segments)`` nodes and node ``i`` is ``segments[i].start``.

Node types follow Inkscape (``sodipodi:nodetypes`` letters): corner ("c",
Inkscape's cusp), smooth ("s"), symmetric ("z") and auto ("a").
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from enum import StrEnum

from chareditor.core.geometry.bezier import Cubic, Line, Quadratic, Segment
from chareditor.core.geometry.transform import BBox, Point, Transform


class NodeType(StrEnum):
    CORNER = "c"
    SMOOTH = "s"
    SYMMETRIC = "z"
    AUTO = "a"

    @staticmethod
    def from_char(char: str) -> NodeType:
        try:
            return NodeType(char)
        except ValueError:
            return NodeType.CORNER


_COLLINEAR_EPS = 1e-6


def _handle_in(seg: Segment) -> Point | None:
    """Control point next to the segment's end (None for lines)."""
    if isinstance(seg, Cubic):
        return seg.p2
    if isinstance(seg, Quadratic):
        return seg.p1
    return None


def _handle_out(seg: Segment) -> Point | None:
    """Control point next to the segment's start (None for lines)."""
    if isinstance(seg, Cubic | Quadratic):
        return seg.p1
    return None


def _direction_point(
    node: Point,
    seg: Segment | None,
    handle: Callable[[Segment], Point | None],
    at_end: bool,
) -> Point | None:
    """Nearest control point that gives the segment's direction at ``node``."""
    if seg is None:
        return None
    h = handle(seg)
    if h is not None and h.distance_to(node) > 1e-9:
        return h
    return seg.start if at_end else seg.end


def _infer_type(node: Point, before: Point | None, after: Point | None) -> NodeType:
    """Smooth when the incoming and outgoing directions are collinear."""
    if before is None or after is None:
        return NodeType.CORNER
    v1, v2 = node - before, after - node
    l1, l2 = v1.length(), v2.length()
    if l1 < 1e-9 or l2 < 1e-9:
        return NodeType.CORNER
    cross = (v1.x * v2.y - v1.y * v2.x) / (l1 * l2)
    dot = v1.x * v2.x + v1.y * v2.y
    if abs(cross) > _COLLINEAR_EPS or dot <= 0:
        return NodeType.CORNER
    return NodeType.SYMMETRIC if abs(l1 - l2) < 1e-6 * max(l1, l2) else NodeType.SMOOTH


@dataclass(frozen=True, slots=True)
class Subpath:
    start: Point
    segments: tuple[Segment, ...] = ()
    closed: bool = False
    # One type per node; missing entries count as corner.
    node_types: tuple[NodeType, ...] = ()

    def __post_init__(self) -> None:
        current = self.start
        for seg in self.segments:
            if seg.start != current:
                raise ValueError(f"Discontinuous subpath at {seg.start} (expected {current})")
            current = seg.end
        if self.closed and self.segments and current != self.start:
            raise ValueError("Closed subpath must end at its start point")

    # --- nodes ------------------------------------------------------------

    @property
    def node_count(self) -> int:
        if self.closed:
            return max(1, len(self.segments))
        return len(self.segments) + 1

    def nodes(self) -> list[Point]:
        if not self.segments:
            return [self.start]
        pts = [seg.start for seg in self.segments]
        if not self.closed:
            pts.append(self.segments[-1].end)
        return pts

    def node_type(self, index: int) -> NodeType:
        return self.node_types[index] if index < len(self.node_types) else NodeType.CORNER

    def segment_in(self, index: int) -> Segment | None:
        """Segment that ends at node ``index``."""
        if index > 0:
            return self.segments[index - 1]
        return self.segments[-1] if self.closed and self.segments else None

    def segment_out(self, index: int) -> Segment | None:
        """Segment that starts at node ``index``."""
        return self.segments[index] if index < len(self.segments) else None

    def with_inferred_types(self) -> Subpath:
        """Copy whose node types are guessed from handle directions."""
        types: list[NodeType] = []
        for i, node in enumerate(self.nodes()):
            seg_in, seg_out = self.segment_in(i), self.segment_out(i)
            before = _direction_point(node, seg_in, _handle_in, at_end=True)
            after = _direction_point(node, seg_out, _handle_out, at_end=False)
            types.append(_infer_type(node, before, after))
        return replace(self, node_types=tuple(types))

    # --- geometry ---------------------------------------------------------

    @property
    def end(self) -> Point:
        return self.segments[-1].end if self.segments else self.start

    def bbox(self) -> BBox:
        box = BBox(self.start.x, self.start.y, 0.0, 0.0)
        for seg in self.segments:
            box = box.united(seg.bbox())
        return box

    def transformed(self, transform: Transform) -> Subpath:
        return replace(
            self,
            start=transform.map(self.start),
            segments=tuple(seg.transformed(transform) for seg in self.segments),
        )

    def reversed(self) -> Subpath:
        segments = tuple(seg.reversed() for seg in reversed(self.segments))
        types = list(self.node_types) + [NodeType.CORNER] * (self.node_count - len(self.node_types))
        if self.closed:
            # Node 0 stays first; the rest reverse.
            types = types[:1] + types[1:][::-1]
        else:
            types.reverse()
        start = segments[0].start if segments else self.start
        return Subpath(start, segments, self.closed, tuple(types))

    def length(self) -> float:
        return sum(seg.length() for seg in self.segments)

    def flatten(self, tolerance: float = 0.25) -> list[Point]:
        pts = [self.start]
        for seg in self.segments:
            pts += seg.flatten(tolerance)[1:]
        return pts


@dataclass(frozen=True, slots=True)
class PathData:
    """Geometry of a ``Path`` element: a list of subpaths."""

    subpaths: tuple[Subpath, ...] = field(default_factory=tuple)

    def is_empty(self) -> bool:
        return not self.subpaths

    def bbox(self) -> BBox | None:
        if not self.subpaths:
            return None
        box = self.subpaths[0].bbox()
        for sp in self.subpaths[1:]:
            box = box.united(sp.bbox())
        return box

    def transformed(self, transform: Transform) -> PathData:
        return PathData(tuple(sp.transformed(transform) for sp in self.subpaths))

    def reversed(self) -> PathData:
        return PathData(tuple(sp.reversed() for sp in self.subpaths))

    def node_count(self) -> int:
        return sum(sp.node_count for sp in self.subpaths)

    # --- sodipodi:nodetypes -------------------------------------------------

    def node_types_string(self) -> str:
        """Types in Inkscape's format (closed subpaths repeat their first node)."""
        chars: list[str] = []
        for sp in self.subpaths:
            types = [sp.node_type(i).value for i in range(sp.node_count)]
            if sp.closed:
                types.append(types[0])
            chars += types
        return "".join(chars)

    def with_node_types(self, text: str | None) -> PathData:
        """Apply a ``sodipodi:nodetypes`` string; infer types when it does not fit.

        Accepts Inkscape's format and the variant without the repeated first node.
        """
        if text:
            for repeat_first in (True, False):
                expected = sum(
                    sp.node_count + (1 if sp.closed and repeat_first else 0) for sp in self.subpaths
                )
                if len(text) != expected:
                    continue
                result: list[Subpath] = []
                pos = 0
                for sp in self.subpaths:
                    n = sp.node_count
                    types = tuple(NodeType.from_char(c) for c in text[pos : pos + n])
                    result.append(replace(sp, node_types=types))
                    pos += n + (1 if sp.closed and repeat_first else 0)
                return PathData(tuple(result))
        return PathData(tuple(sp.with_inferred_types() for sp in self.subpaths))


def polyline(points: list[Point], closed: bool = False) -> Subpath:
    """Subpath of straight segments through ``points``."""
    if not points:
        raise ValueError("A subpath needs at least one point")
    pts = list(points)
    if closed and len(pts) > 1 and pts[-1] != pts[0]:
        pts.append(pts[0])
    segments = tuple(Line(a, b) for a, b in itertools.pairwise(pts))
    return Subpath(pts[0], segments, closed and len(points) > 1)


def ellipse_subpath(cx: float, cy: float, rx: float, ry: float) -> Subpath:
    """Closed 4-cubic approximation of an ellipse (starts at the rightmost point)."""
    k = 4 * (math.sqrt(2) - 1) / 3
    kx, ky = rx * k, ry * k
    p = [Point(cx + rx, cy), Point(cx, cy + ry), Point(cx - rx, cy), Point(cx, cy - ry)]
    segments = (
        Cubic(p[0], Point(cx + rx, cy + ky), Point(cx + kx, cy + ry), p[1]),
        Cubic(p[1], Point(cx - kx, cy + ry), Point(cx - rx, cy + ky), p[2]),
        Cubic(p[2], Point(cx - rx, cy - ky), Point(cx - kx, cy - ry), p[3]),
        Cubic(p[3], Point(cx + kx, cy - ry), Point(cx + rx, cy - ky), p[0]),
    )
    return Subpath(p[0], segments, True, (NodeType.SYMMETRIC,) * 4)
