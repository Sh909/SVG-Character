"""Bézier segments: lines, quadratics and cubics.

Segments are immutable and expressed by their control points. Each one supports
evaluation, derivatives, splitting (de Casteljau), exact bounding boxes (roots
of the derivative), arc length (Gauss-Legendre with adaptive subdivision),
nearest-point queries and affine transforms.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import ClassVar

from chareditor.core.geometry.transform import BBox, Point, Transform

# 5-point Gauss-Legendre nodes and weights on [-1, 1].
_GAUSS = (
    (0.0, 0.5688888888888889),
    (-0.5384693101056831, 0.4786286704993665),
    (0.5384693101056831, 0.4786286704993665),
    (-0.9061798459386640, 0.2369268850561891),
    (0.9061798459386640, 0.2369268850561891),
)


def lerp(a: Point, b: Point, t: float) -> Point:
    return Point(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t)


def _quadratic_roots(a: float, b: float, c: float) -> list[float]:
    """Real roots of ``a*t^2 + b*t + c`` (degenerate cases included)."""
    if abs(a) < 1e-12:
        return [] if abs(b) < 1e-12 else [-c / b]
    disc = b * b - 4 * a * c
    if disc < 0:
        return []
    sq = math.sqrt(disc)
    # Numerically stable form.
    q = -0.5 * (b + math.copysign(sq, b))
    roots = [q / a]
    if abs(q) > 1e-12:
        roots.append(c / q)
    return roots


class Segment:
    """Common interface of all segment kinds."""

    __slots__ = ()

    KIND: ClassVar[str] = "segment"

    @property
    def start(self) -> Point:
        raise NotImplementedError

    @property
    def end(self) -> Point:
        raise NotImplementedError

    def points(self) -> tuple[Point, ...]:
        raise NotImplementedError

    def point_at(self, t: float) -> Point:
        raise NotImplementedError

    def derivative_at(self, t: float) -> Point:
        raise NotImplementedError

    def split(self, t: float) -> tuple[Segment, Segment]:
        raise NotImplementedError

    def reversed(self) -> Segment:
        raise NotImplementedError

    def transformed(self, transform: Transform) -> Segment:
        raise NotImplementedError

    def to_cubic(self) -> Cubic:
        raise NotImplementedError

    def _extrema_t(self) -> list[float]:
        """Parameters in (0, 1) where x' or y' is zero."""
        return []

    # --- derived queries ---------------------------------------------------

    def tangent_at(self, t: float) -> Point:
        """Unit tangent; falls back to the chord when the derivative vanishes."""
        d = self.derivative_at(t)
        if d.length() < 1e-12:
            d = self.end - self.start
        n = d.length()
        return Point(d.x / n, d.y / n) if n > 1e-12 else Point(0.0, 0.0)

    def bbox(self) -> BBox:
        pts = [self.start, self.end]
        pts += [self.point_at(t) for t in self._extrema_t()]
        return BBox.from_points(pts)

    def control_bbox(self) -> BBox:
        return BBox.from_points(list(self.points()))

    def length(self, tolerance: float = 1e-6) -> float:
        return self._length_between(0.0, 1.0, tolerance, depth=0)

    def _gauss_length(self, t0: float, t1: float) -> float:
        half = (t1 - t0) / 2
        mid = (t0 + t1) / 2
        return half * sum(w * self.derivative_at(mid + half * x).length() for x, w in _GAUSS)

    def _length_between(self, t0: float, t1: float, tolerance: float, depth: int) -> float:
        whole = self._gauss_length(t0, t1)
        mid = (t0 + t1) / 2
        parts = self._gauss_length(t0, mid) + self._gauss_length(mid, t1)
        if depth >= 12 or abs(whole - parts) <= tolerance:
            return parts
        return self._length_between(t0, mid, tolerance / 2, depth + 1) + self._length_between(
            mid, t1, tolerance / 2, depth + 1
        )

    def nearest_t(self, p: tuple[float, float], samples: int = 16) -> float:
        """Parameter of the point on the segment closest to ``p``."""
        target = Point(p[0], p[1])
        best_t = min(
            (i / samples for i in range(samples + 1)),
            key=lambda t: self.point_at(t).distance_to(target),
        )
        # Newton iterations on f(t) = (B(t) - p) · B'(t).
        t = best_t
        for _ in range(8):
            diff = self.point_at(t) - target
            d1 = self.derivative_at(t)
            d2 = self._second_derivative_at(t)
            num = diff.x * d1.x + diff.y * d1.y
            den = d1.x * d1.x + d1.y * d1.y + diff.x * d2.x + diff.y * d2.y
            if abs(den) < 1e-12:
                break
            t_new = min(1.0, max(0.0, t - num / den))
            if abs(t_new - t) < 1e-12:
                t = t_new
                break
            t = t_new
        if self.point_at(t).distance_to(target) > self.point_at(best_t).distance_to(target):
            return best_t
        return t

    def distance_to(self, p: tuple[float, float]) -> float:
        return self.point_at(self.nearest_t(p)).distance_to(p)

    def _second_derivative_at(self, t: float) -> Point:
        return Point(0.0, 0.0)

    def flatten(self, tolerance: float = 0.25) -> list[Point]:
        """Polyline approximation (start point included)."""
        return [self.start, self.end]


@dataclass(frozen=True, slots=True)
class Line(Segment):
    KIND: ClassVar[str] = "line"

    p0: Point
    p1: Point

    @property
    def start(self) -> Point:
        return self.p0

    @property
    def end(self) -> Point:
        return self.p1

    def points(self) -> tuple[Point, ...]:
        return (self.p0, self.p1)

    def point_at(self, t: float) -> Point:
        return lerp(self.p0, self.p1, t)

    def derivative_at(self, t: float) -> Point:
        return self.p1 - self.p0

    def split(self, t: float) -> tuple[Line, Line]:
        m = self.point_at(t)
        return Line(self.p0, m), Line(m, self.p1)

    def reversed(self) -> Line:
        return Line(self.p1, self.p0)

    def transformed(self, transform: Transform) -> Line:
        return Line(transform.map(self.p0), transform.map(self.p1))

    def to_cubic(self) -> Cubic:
        return Cubic(self.p0, lerp(self.p0, self.p1, 1 / 3), lerp(self.p0, self.p1, 2 / 3), self.p1)

    def length(self, tolerance: float = 1e-6) -> float:
        return self.p0.distance_to(self.p1)

    def nearest_t(self, p: tuple[float, float], samples: int = 16) -> float:
        d = self.p1 - self.p0
        n2 = d.x * d.x + d.y * d.y
        if n2 < 1e-24:
            return 0.0
        t = ((p[0] - self.p0.x) * d.x + (p[1] - self.p0.y) * d.y) / n2
        return min(1.0, max(0.0, t))


@dataclass(frozen=True, slots=True)
class Quadratic(Segment):
    KIND: ClassVar[str] = "quadratic"

    p0: Point
    p1: Point
    p2: Point

    @property
    def start(self) -> Point:
        return self.p0

    @property
    def end(self) -> Point:
        return self.p2

    def points(self) -> tuple[Point, ...]:
        return (self.p0, self.p1, self.p2)

    def point_at(self, t: float) -> Point:
        mt = 1 - t
        a, b, c = mt * mt, 2 * mt * t, t * t
        return Point(
            a * self.p0.x + b * self.p1.x + c * self.p2.x,
            a * self.p0.y + b * self.p1.y + c * self.p2.y,
        )

    def derivative_at(self, t: float) -> Point:
        return 2 * (1 - t) * (self.p1 - self.p0) + 2 * t * (self.p2 - self.p1)

    def _second_derivative_at(self, t: float) -> Point:
        return 2 * (self.p2 - 2 * self.p1 + self.p0)

    def split(self, t: float) -> tuple[Quadratic, Quadratic]:
        a = lerp(self.p0, self.p1, t)
        b = lerp(self.p1, self.p2, t)
        m = lerp(a, b, t)
        return Quadratic(self.p0, a, m), Quadratic(m, b, self.p2)

    def reversed(self) -> Quadratic:
        return Quadratic(self.p2, self.p1, self.p0)

    def transformed(self, transform: Transform) -> Quadratic:
        return Quadratic(*(transform.map(p) for p in self.points()))

    def to_cubic(self) -> Cubic:
        """Exact degree elevation."""
        return Cubic(
            self.p0,
            lerp(self.p0, self.p1, 2 / 3),
            lerp(self.p2, self.p1, 2 / 3),
            self.p2,
        )

    def _extrema_t(self) -> list[float]:
        result = []
        for i in (0, 1):
            den = self.p0[i] - 2 * self.p1[i] + self.p2[i]
            if abs(den) > 1e-12:
                t = (self.p0[i] - self.p1[i]) / den
                if 0 < t < 1:
                    result.append(t)
        return result

    def flatten(self, tolerance: float = 0.25) -> list[Point]:
        return self.to_cubic().flatten(tolerance)


@dataclass(frozen=True, slots=True)
class Cubic(Segment):
    KIND: ClassVar[str] = "cubic"

    p0: Point
    p1: Point
    p2: Point
    p3: Point

    @property
    def start(self) -> Point:
        return self.p0

    @property
    def end(self) -> Point:
        return self.p3

    def points(self) -> tuple[Point, ...]:
        return (self.p0, self.p1, self.p2, self.p3)

    def point_at(self, t: float) -> Point:
        mt = 1 - t
        a, b, c, d = mt * mt * mt, 3 * mt * mt * t, 3 * mt * t * t, t * t * t
        return Point(
            a * self.p0.x + b * self.p1.x + c * self.p2.x + d * self.p3.x,
            a * self.p0.y + b * self.p1.y + c * self.p2.y + d * self.p3.y,
        )

    def derivative_at(self, t: float) -> Point:
        mt = 1 - t
        return (
            3 * mt * mt * (self.p1 - self.p0)
            + 6 * mt * t * (self.p2 - self.p1)
            + 3 * t * t * (self.p3 - self.p2)
        )

    def _second_derivative_at(self, t: float) -> Point:
        return 6 * (1 - t) * (self.p2 - 2 * self.p1 + self.p0) + 6 * t * (
            self.p3 - 2 * self.p2 + self.p1
        )

    def split(self, t: float) -> tuple[Cubic, Cubic]:
        a = lerp(self.p0, self.p1, t)
        b = lerp(self.p1, self.p2, t)
        c = lerp(self.p2, self.p3, t)
        ab = lerp(a, b, t)
        bc = lerp(b, c, t)
        m = lerp(ab, bc, t)
        return Cubic(self.p0, a, ab, m), Cubic(m, bc, c, self.p3)

    def reversed(self) -> Cubic:
        return Cubic(self.p3, self.p2, self.p1, self.p0)

    def transformed(self, transform: Transform) -> Cubic:
        return Cubic(*(transform.map(p) for p in self.points()))

    def to_cubic(self) -> Cubic:
        return self

    def _extrema_t(self) -> list[float]:
        result = []
        for i in (0, 1):
            # B'(t)/3 = a t^2 + b t + c
            p0, p1, p2, p3 = self.p0[i], self.p1[i], self.p2[i], self.p3[i]
            a = -p0 + 3 * p1 - 3 * p2 + p3
            b = 2 * (p0 - 2 * p1 + p2)
            c = p1 - p0
            result += [t for t in _quadratic_roots(a, b, c) if 0 < t < 1]
        return result

    def flatness(self) -> float:
        """Upper bound of the distance between the curve and its chord (squared / 16)."""
        ux = (3 * self.p1.x - 2 * self.p0.x - self.p3.x) ** 2
        uy = (3 * self.p1.y - 2 * self.p0.y - self.p3.y) ** 2
        vx = (3 * self.p2.x - self.p0.x - 2 * self.p3.x) ** 2
        vy = (3 * self.p2.y - self.p0.y - 2 * self.p3.y) ** 2
        return math.sqrt(max(ux, vx) + max(uy, vy)) / 4

    def flatten(self, tolerance: float = 0.25) -> list[Point]:
        result = [self.p0]
        stack: list[Cubic] = [self]
        while stack:
            seg = stack.pop()
            if seg.flatness() <= tolerance or seg.p0.distance_to(seg.p3) < 1e-9:
                result.append(seg.p3)
            else:
                first, second = seg.split(0.5)
                stack.append(second)
                stack.append(first)
        return result
