"""2D affine transforms and points.

Matrices follow the SVG convention::

    | a c e |
    | b d f |
    | 0 0 1 |

so a point maps as ``x' = a*x + c*y + e`` and ``y' = b*x + d*y + f``.
``A @ B`` means "apply B first, then A".
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import NamedTuple


class Point(NamedTuple):
    x: float
    y: float

    def __add__(self, other: object) -> Point:  # type: ignore[override]
        if not isinstance(other, tuple):
            return NotImplemented
        return Point(self.x + other[0], self.y + other[1])

    def __sub__(self, other: tuple[float, float]) -> Point:
        return Point(self.x - other[0], self.y - other[1])

    def __mul__(self, k: object) -> Point:  # type: ignore[override]
        if not isinstance(k, int | float):
            return NotImplemented
        return Point(self.x * k, self.y * k)

    __rmul__ = __mul__

    def __neg__(self) -> Point:
        return Point(-self.x, -self.y)

    def length(self) -> float:
        return math.hypot(self.x, self.y)

    def distance_to(self, other: tuple[float, float]) -> float:
        return math.hypot(self.x - other[0], self.y - other[1])

    def angle(self) -> float:
        """Angle of the vector in degrees, measured from +X towards +Y."""
        return math.degrees(math.atan2(self.y, self.x))


@dataclass(frozen=True, slots=True)
class BBox:
    """Axis-aligned rectangle (x, y is the top-left corner)."""

    x: float
    y: float
    width: float
    height: float

    @staticmethod
    def from_points(points: list[Point] | list[tuple[float, float]]) -> BBox:
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        return BBox(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

    @property
    def left(self) -> float:
        return self.x

    @property
    def top(self) -> float:
        return self.y

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    @property
    def center(self) -> Point:
        return Point(self.x + self.width / 2, self.y + self.height / 2)

    def corners(self) -> list[Point]:
        """Corners in clockwise order starting at the top-left."""
        return [
            Point(self.left, self.top),
            Point(self.right, self.top),
            Point(self.right, self.bottom),
            Point(self.left, self.bottom),
        ]

    def united(self, other: BBox) -> BBox:
        return BBox.from_points(self.corners() + other.corners())

    def contains_point(self, p: tuple[float, float]) -> bool:
        return self.left <= p[0] <= self.right and self.top <= p[1] <= self.bottom

    def contains_rect(self, other: BBox) -> bool:
        return (
            self.left <= other.left
            and self.top <= other.top
            and other.right <= self.right
            and other.bottom <= self.bottom
        )

    def intersects(self, other: BBox) -> bool:
        return not (
            other.left > self.right
            or other.right < self.left
            or other.top > self.bottom
            or other.bottom < self.top
        )


@dataclass(frozen=True, slots=True)
class Decomposition:
    """Transform split into translate · rotate · skewX · scale."""

    translate_x: float
    translate_y: float
    rotation: float  # degrees
    scale_x: float
    scale_y: float
    skew_x: float  # degrees


@dataclass(frozen=True, slots=True)
class Transform:
    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    e: float = 0.0
    f: float = 0.0

    # --- constructors -----------------------------------------------------

    @staticmethod
    def identity() -> Transform:
        return Transform()

    @staticmethod
    def translate(tx: float, ty: float = 0.0) -> Transform:
        return Transform(e=tx, f=ty)

    @staticmethod
    def scale(sx: float, sy: float | None = None, cx: float = 0.0, cy: float = 0.0) -> Transform:
        sy = sx if sy is None else sy
        return Transform(sx, 0.0, 0.0, sy, cx - sx * cx, cy - sy * cy)

    @staticmethod
    def rotate(degrees: float, cx: float = 0.0, cy: float = 0.0) -> Transform:
        r = math.radians(degrees)
        cos, sin = math.cos(r), math.sin(r)
        # Snap tiny values so multiples of 90 degrees stay exact.
        cos = 0.0 if abs(cos) < 1e-15 else cos
        sin = 0.0 if abs(sin) < 1e-15 else sin
        rot = Transform(cos, sin, -sin, cos, 0.0, 0.0)
        if cx == 0.0 and cy == 0.0:
            return rot
        return Transform.translate(cx, cy) @ rot @ Transform.translate(-cx, -cy)

    @staticmethod
    def skew_x(degrees: float) -> Transform:
        return Transform(c=math.tan(math.radians(degrees)))

    @staticmethod
    def skew_y(degrees: float) -> Transform:
        return Transform(b=math.tan(math.radians(degrees)))

    @staticmethod
    def compose(d: Decomposition) -> Transform:
        return (
            Transform.translate(d.translate_x, d.translate_y)
            @ Transform.rotate(d.rotation)
            @ Transform.skew_x(d.skew_x)
            @ Transform.scale(d.scale_x, d.scale_y)
        )

    # --- operations -------------------------------------------------------

    def __matmul__(self, o: Transform) -> Transform:
        return Transform(
            self.a * o.a + self.c * o.b,
            self.b * o.a + self.d * o.b,
            self.a * o.c + self.c * o.d,
            self.b * o.c + self.d * o.d,
            self.a * o.e + self.c * o.f + self.e,
            self.b * o.e + self.d * o.f + self.f,
        )

    def determinant(self) -> float:
        return self.a * self.d - self.b * self.c

    def inverted(self) -> Transform:
        det = self.determinant()
        if abs(det) < 1e-12:
            raise ValueError("Transform is not invertible")
        a, b, c, d = self.d / det, -self.b / det, -self.c / det, self.a / det
        return Transform(a, b, c, d, -(a * self.e + c * self.f), -(b * self.e + d * self.f))

    def map(self, p: tuple[float, float]) -> Point:
        x, y = p
        return Point(self.a * x + self.c * y + self.e, self.b * x + self.d * y + self.f)

    def map_vector(self, v: tuple[float, float]) -> Point:
        """Map a direction (ignores translation)."""
        x, y = v
        return Point(self.a * x + self.c * y, self.b * x + self.d * y)

    def map_rect(self, r: BBox) -> BBox:
        """Bounding box of the transformed rectangle."""
        return BBox.from_points([self.map(p) for p in r.corners()])

    def decompose(self) -> Decomposition:
        """Split into translate · rotate · skewX · scale (scale_y absorbs reflection)."""
        a, b, c, d = self.a, self.b, self.c, self.d
        sx = math.hypot(a, b)
        if sx < 1e-12:
            return Decomposition(self.e, self.f, 0.0, 0.0, math.hypot(c, d), 0.0)
        rotation = math.degrees(math.atan2(b, a))
        det = a * d - b * c
        sy = det / sx
        skew = math.degrees(math.atan((a * c + b * d) / (sx * sy))) if abs(sy) > 1e-12 else 0.0
        return Decomposition(self.e, self.f, rotation, sx, sy, skew)

    def is_identity(self, eps: float = 1e-9) -> bool:
        return self.almost_equal(Transform(), eps)

    def has_rotation_or_skew(self, eps: float = 1e-9) -> bool:
        return abs(self.b) > eps or abs(self.c) > eps

    def almost_equal(self, other: Transform, eps: float = 1e-9) -> bool:
        return all(abs(x - y) <= eps for x, y in zip(self.to_list(), other.to_list(), strict=True))

    def to_list(self) -> list[float]:
        return [self.a, self.b, self.c, self.d, self.e, self.f]

    @staticmethod
    def from_list(values: list[float]) -> Transform:
        return Transform(*values)
