"""Curve fitting: approximate a sequence of points with cubic Béziers.

Implements the algorithm from Philip J. Schneider, "An Algorithm for
Automatically Fitting Digitized Curves" (Graphics Gems, 1990):

1. parameterize the points by chord length;
2. solve a 2x2 least-squares system for the handle lengths, keeping the end
   tangents fixed;
3. if the error is close to the tolerance, improve the parameters with Newton
   iterations and retry; otherwise split at the worst point and recurse.

Used by the pencil tool and by node deletion (which refits the removed stretch).
"""

from __future__ import annotations

import itertools

from chareditor.core.geometry.bezier import Cubic
from chareditor.core.geometry.transform import Point

_MAX_REPARAMETERIZE = 4


def _unit(v: Point) -> Point:
    n = v.length()
    return Point(v.x / n, v.y / n) if n > 1e-12 else Point(0.0, 0.0)


def _dot(a: Point, b: Point) -> float:
    return a.x * b.x + a.y * b.y


def chord_length_parameters(points: list[Point]) -> list[float]:
    u = [0.0]
    for a, b in itertools.pairwise(points):
        u.append(u[-1] + a.distance_to(b))
    total = u[-1]
    if total < 1e-12:
        return [i / max(1, len(points) - 1) for i in range(len(points))]
    return [x / total for x in u]


def fit_cubic_with_tangents(
    points: list[Point],
    tangent_start: Point,
    tangent_end: Point,
    params: list[float] | None = None,
) -> Cubic:
    """Least-squares cubic through ``points`` with fixed end points and tangents.

    ``tangent_start`` points from the first point into the curve and
    ``tangent_end`` from the last point back into the curve (unit vectors).
    """
    p0, p3 = points[0], points[-1]
    u = params if params is not None else chord_length_parameters(points)
    t1, t2 = _unit(tangent_start), _unit(tangent_end)
    c00 = c01 = c11 = x0 = x1 = 0.0
    for p, t in zip(points, u, strict=True):
        mt = 1 - t
        b0, b1, b2, b3 = mt * mt * mt, 3 * mt * mt * t, 3 * mt * t * t, t * t * t
        a1 = t1 * b1
        a2 = t2 * b2
        c00 += _dot(a1, a1)
        c01 += _dot(a1, a2)
        c11 += _dot(a2, a2)
        rest = p - (p0 * (b0 + b1) + p3 * (b2 + b3))
        x0 += _dot(a1, rest)
        x1 += _dot(a2, rest)
    det = c00 * c11 - c01 * c01
    seg_length = p0.distance_to(p3)
    alpha1 = alpha2 = 0.0
    if abs(det) > 1e-12:
        alpha1 = (x0 * c11 - x1 * c01) / det
        alpha2 = (c00 * x1 - c01 * x0) / det
    eps = 1e-6 * seg_length
    if alpha1 < eps or alpha2 < eps:
        # Degenerate system: fall back to the Wu/Barsky heuristic.
        alpha1 = alpha2 = seg_length / 3
    return Cubic(p0, p0 + t1 * alpha1, p3 + t2 * alpha2, p3)


def _max_error(points: list[Point], curve: Cubic, u: list[float]) -> tuple[float, int]:
    worst, index = 0.0, len(points) // 2
    for i in range(1, len(points) - 1):
        d = curve.point_at(u[i]).distance_to(points[i])
        if d > worst:
            worst, index = d, i
    return worst, index


def _reparameterize(points: list[Point], curve: Cubic, u: list[float]) -> list[float]:
    """One Newton-Raphson step per point towards the closest curve parameter."""
    result = []
    for p, t in zip(points, u, strict=True):
        diff = curve.point_at(t) - p
        d1 = curve.derivative_at(t)
        d2 = curve._second_derivative_at(t)
        num = _dot(diff, d1)
        den = _dot(d1, d1) + _dot(diff, d2)
        result.append(min(1.0, max(0.0, t - num / den)) if abs(den) > 1e-12 else t)
    return result


def fit_cubic_refined(
    points: list[Point], tangent_start: Point, tangent_end: Point, iterations: int = 8
) -> Cubic:
    """``fit_cubic_with_tangents`` improved by Newton reparameterization."""
    u = chord_length_parameters(points)
    curve = fit_cubic_with_tangents(points, tangent_start, tangent_end, u)
    for _ in range(iterations):
        u = _reparameterize(points, curve, u)
        curve = fit_cubic_with_tangents(points, tangent_start, tangent_end, u)
    return curve


def _fit(points: list[Point], t1: Point, t2: Point, tolerance: float, depth: int) -> list[Cubic]:
    if len(points) == 2:
        d = points[0].distance_to(points[1]) / 3
        return [Cubic(points[0], points[0] + t1 * d, points[1] + t2 * d, points[1])]
    u = chord_length_parameters(points)
    curve = fit_cubic_with_tangents(points, t1, t2, u)
    error, split = _max_error(points, curve, u)
    if error <= tolerance:
        return [curve]
    if error <= tolerance * 4:
        for _ in range(_MAX_REPARAMETERIZE):
            u = _reparameterize(points, curve, u)
            curve = fit_cubic_with_tangents(points, t1, t2, u)
            error, split = _max_error(points, curve, u)
            if error <= tolerance:
                return [curve]
    if depth > 32:
        return [curve]
    center = _unit(points[split - 1] - points[split + 1])
    if center == Point(0.0, 0.0):
        # Neighbours coincide (the stroke turns back): use the incoming direction.
        center = _unit(points[split - 1] - points[split])
    left = _fit(points[: split + 1], t1, center, tolerance, depth + 1)
    right = _fit(points[split:], -center, t2, tolerance, depth + 1)
    return left + right


def _dedupe(points: list[Point]) -> list[Point]:
    result = [points[0]]
    for p in points[1:]:
        if p.distance_to(result[-1]) > 1e-9:
            result.append(p)
    return result


def fit_curve(points: list[Point], tolerance: float) -> list[Cubic]:
    """Chain of cubics within ``tolerance`` of ``points`` (open polyline)."""
    pts = _dedupe(points)
    if len(pts) < 2:
        return []
    t1 = _end_tangent(pts)
    t2 = _end_tangent(pts[::-1])
    return _fit(pts, t1, t2, tolerance, 0)


def fit_curve_with_tangents(
    points: list[Point], t1: Point, t2: Point, tolerance: float
) -> list[Cubic]:
    """Like ``fit_curve`` with given unit end tangents (``t2`` points back into the
    curve), so fitted runs join smoothly or keep their corners."""
    pts = _dedupe(points)
    if len(pts) < 2:
        return []
    if t1 == Point(0.0, 0.0):
        t1 = _end_tangent(pts)
    if t2 == Point(0.0, 0.0):
        t2 = _end_tangent(pts[::-1])
    return _fit(pts, t1, t2, tolerance, 0)


def _end_tangent(points: list[Point], count: int = 5) -> Point:
    """Direction from ``points[0]`` into the curve, averaged over the first points
    so that jitter at the very start of a stroke does not bend the curve."""
    p0 = points[0]
    total = Point(0.0, 0.0)
    for p in points[1 : count + 1]:
        total = total + _unit(p - p0)
    direction = _unit(total)
    return direction if direction != Point(0.0, 0.0) else _unit(points[1] - p0)
