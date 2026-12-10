"""Gradients through a mesh: a gradient cut into flat bands that bend like the outline.

No renderer can draw a gradient along a curved axis, but a gradient is the same colour along
each line across its axis (each circle, if radial). Those lines are kept as points and go
through the same meshes as the outline, and each band between two lines takes one flat colour.
Bands are thin enough that a step of colour cannot be seen.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import lru_cache

from chareditor.core.elements import Element
from chareditor.core.geometry.transform import BBox, Point
from chareditor.core.mesh import AnyMesh
from chareditor.core.style import Color, LinearGradient, Paint, RadialGradient, Spread

COLOR_STEP = 2  # largest change of a channel between one band and the next
MAX_BANDS = 256
MIN_BANDS = 16  # even a flat stretch needs lines, for the mesh to bend it
MIN_POINTS = 16
MAX_POINTS = 48
POINTS_PER_CELL = 2
CIRCLE_POINTS = 64
MARGIN = 0.05  # bands reach past the shape by this fraction of its size


@dataclass(frozen=True, slots=True)
class GradientBands:
    """``colors[i]`` fills between lines ``i`` and ``i + 1``. All the lines are in ``points``,
    one after the other, with ``size`` points each. Closed lines are the circles of a radial
    gradient, so a band is a ring. Points are in the element's local coordinates."""

    points: tuple[Point, ...]
    size: int
    colors: tuple[Color, ...]
    closed: bool

    def line(self, index: int) -> tuple[Point, ...]:
        return self.points[index * self.size : (index + 1) * self.size]

    def polygons(self, band: int) -> tuple[tuple[Point, ...], ...]:
        """The band as polygons to fill with the even-odd rule. Neighbours share their
        points, so nothing shows between them."""
        first, second = self.line(band), self.line(band + 1)
        return (first, second) if self.closed else (first + second[::-1],)


def _unit_edges(gradient: LinearGradient | RadialGradient, step: int) -> list[float]:
    """Where bands end along one period of the gradient, from 0 to 1."""
    edges = {0.0, 1.0}
    stops = gradient.sorted_stops()
    for stop in stops:
        edges.add(min(1.0, max(0.0, stop.offset)))
    for a, b in itertools.pairwise(stops):
        if b.offset > a.offset:
            change = max(
                abs(a.color.r - b.color.r),
                abs(a.color.g - b.color.g),
                abs(a.color.b - b.color.b),
                abs(a.color.a - b.color.a),
            )
            steps = max(1, math.ceil(change / step))
            for k in range(1, steps):
                edges.add(min(1.0, max(0.0, a.offset + (b.offset - a.offset) * k / steps)))
    return sorted(edges)


def _edges(
    gradient: LinearGradient | RadialGradient, low: float, high: float, step: int
) -> list[float]:
    """Where bands end from ``low`` to ``high``, in offsets along the gradient."""
    unit = _unit_edges(gradient, step)
    if gradient.spread == Spread.PAD:
        found = {t for t in unit if low < t < high}
    else:
        found = set()
        for period in range(math.floor(low), math.ceil(high)):
            mirrored = gradient.spread == Spread.REFLECT and period % 2 != 0
            for t in unit:
                at = period + (1.0 - t if mirrored else t)
                if low < at < high:
                    found.add(at)
            if len(found) > MAX_BANDS:
                break
    edges = [low, *sorted(found), high]
    if len(edges) > MAX_BANDS:
        return [low + (high - low) * k / MAX_BANDS for k in range(MAX_BANDS + 1)]
    thickest = (high - low) / MIN_BANDS
    result = [low]
    for a, b in itertools.pairwise(edges):
        pieces = max(1, math.ceil((b - a) / thickest - 1e-9))
        result += [a + (b - a) * k / pieces for k in range(1, pieces + 1)]
    return result


def _color(gradient: LinearGradient | RadialGradient, offset: float) -> Color:
    if gradient.spread == Spread.REPEAT:
        offset -= math.floor(offset)
    elif gradient.spread == Spread.REFLECT:
        offset = 1.0 - abs(offset - 2.0 * math.floor(offset / 2.0) - 1.0)
    return gradient.color_at(offset)


def _corners(box: BBox) -> list[Point]:
    return [
        Point(box.x, box.y),
        Point(box.x + box.width, box.y),
        Point(box.x + box.width, box.y + box.height),
        Point(box.x, box.y + box.height),
    ]


def _linear(
    gradient: LinearGradient, box: BBox, points_per_line: int, step: int
) -> GradientBands | None:
    ax, ay = gradient.x2 - gradient.x1, gradient.y2 - gradient.y1
    length2 = ax * ax + ay * ay
    if length2 < 1e-18:
        return None
    length = math.sqrt(length2)
    to_gradient = gradient.transform.inverted()
    along, across = [], []
    for corner in _corners(box):
        p = to_gradient.map(corner)
        dx, dy = p.x - gradient.x1, p.y - gradient.y1
        along.append((dx * ax + dy * ay) / length2)
        across.append((-dx * ay + dy * ax) / length)
    edges = _edges(gradient, min(along), max(along), step)
    low, high = min(across), max(across)
    px, py = -ay / length, ax / length
    points = []
    for t in edges:
        ox, oy = gradient.x1 + ax * t, gradient.y1 + ay * t
        for k in range(points_per_line):
            s = low + (high - low) * k / (points_per_line - 1)
            points.append(gradient.transform.map((ox + px * s, oy + py * s)))
    colors = tuple(_color(gradient, (a + b) / 2) for a, b in itertools.pairwise(edges))
    return GradientBands(tuple(points), points_per_line, colors, False)


def _reach(d: Point, e: Point, r: float) -> float:
    """Offset at which the circle of a radial gradient reaches a point ``d`` from the focus,
    where ``e`` goes from the focus to the centre."""
    a = e.x * e.x + e.y * e.y - r * r
    half_b = -(d.x * e.x + d.y * e.y)
    c = d.x * d.x + d.y * d.y
    return (-half_b - math.sqrt(max(0.0, half_b * half_b - a * c))) / a


def _radial(
    gradient: RadialGradient, box: BBox, points_per_line: int, step: int
) -> GradientBands | None:
    r = gradient.r
    if r <= 0:
        return None
    ex, ey = gradient.cx - gradient.fx, gradient.cy - gradient.fy
    distance = math.hypot(ex, ey)
    if distance >= r * 0.99:  # SVG: a focus outside the circle is brought to its edge
        shrink = r * 0.99 / distance
        ex, ey = ex * shrink, ey * shrink
    fx, fy = gradient.cx - ex, gradient.cy - ey
    e = Point(ex, ey)
    to_gradient = gradient.transform.inverted()
    reach = []
    for corner in _corners(box):
        p = to_gradient.map(corner)
        reach.append(_reach(Point(p.x - fx, p.y - fy), e, r))
    edges = _edges(gradient, 0.0, max(max(reach), 1e-6), step)
    circle = max(CIRCLE_POINTS, points_per_line)
    angles = [
        (math.cos(2 * math.pi * k / circle), math.sin(2 * math.pi * k / circle))
        for k in range(circle)
    ]
    points = []
    for t in edges:
        ox, oy, radius = fx + ex * t, fy + ey * t, r * t
        for cos, sin in angles:
            points.append(gradient.transform.map((ox + radius * cos, oy + radius * sin)))
    colors = tuple(_color(gradient, (a + b) / 2) for a, b in itertools.pairwise(edges))
    return GradientBands(tuple(points), circle, colors, True)


@lru_cache(maxsize=256)
def _rest_bands(
    gradient: LinearGradient | RadialGradient, box: BBox, points_per_line: int, step: int
) -> GradientBands | None:
    if abs(gradient.transform.determinant()) < 1e-12:
        return None
    if isinstance(gradient, LinearGradient):
        return _linear(gradient, box, points_per_line, step)
    return _radial(gradient, box, points_per_line, step)


def bent_bands(
    element: Element,
    paint: Paint | None,
    meshes: Mapping[str, AnyMesh] | None = None,
    reach: float = 0.0,
    step: int = COLOR_STEP,
) -> GradientBands | None:
    """``paint`` as bands through the meshes that bend ``element``, or None if it needs none:
    it is no gradient, or nothing bends it, so the renderer can draw it as it is. ``reach`` is
    how far past the outline it paints (a stroke), and ``step`` how much a channel can change
    from one band to the next."""
    if not isinstance(paint, LinearGradient | RadialGradient):
        return None
    chain = element.mesh_chain(meshes)
    if not chain:
        return None
    box = element.outline().bbox()
    if box is None:
        return None
    margin = max(box.width, box.height) * MARGIN + 1.0 + reach
    around = BBox(box.x - margin, box.y - margin, box.width + margin * 2, box.height + margin * 2)
    detail = max(mesh.detail() for mesh, _ in chain) * POINTS_PER_CELL
    rest = _rest_bands(paint, around, max(MIN_POINTS, min(MAX_POINTS, detail + 1)), step)
    if rest is None:
        return None
    return replace(rest, points=element.bend_points(rest.points, meshes))
